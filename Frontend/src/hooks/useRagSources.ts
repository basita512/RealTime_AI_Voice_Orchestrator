import { useState, useEffect, useRef } from 'react';

export type RagChunk = {
    doc_name: string;
    page?: number;
    text: string;
    bi_score: number;
    ce_score: number;
};

export type RagSourceEvent = {
    query: string;
    chunks: RagChunk[];
    timestamp: number;
};

const API_BASE = 'http://localhost:8000';
const POLL_INTERVAL_MS = 2000;

export const useRagSources = () => {
    const [sources, setSources] = useState<RagSourceEvent[]>([]);
    const lastTimestampRef = useRef<number>(0);
    const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

    // Record the exact time this hook mounted (Unix time in seconds, matching backend).
    // Any event with timestamp <= sessionStart is from a previous session — ignore it.
    const sessionStartRef = useRef<number>(Date.now() / 1000);

    useEffect(() => {
        const poll = async () => {
            try {
                const res = await fetch(`${API_BASE}/api/rag/latest`);
                if (!res.ok) return;
                const events: RagSourceEvent[] = await res.json();

                // Filter to only events that happened AFTER this page load
                const fresh = events.filter(e => e.timestamp > sessionStartRef.current);

                if (fresh.length === 0) return;

                // Skip re-render if nothing new arrived
                if (fresh[0].timestamp === lastTimestampRef.current) return;

                lastTimestampRef.current = fresh[0].timestamp;
                setSources(fresh);
            } catch {
                // backend not ready yet — ignore silently
            }
        };

        // Immediate poll on mount, then interval
        poll();
        intervalRef.current = setInterval(poll, POLL_INTERVAL_MS);

        return () => {
            if (intervalRef.current) clearInterval(intervalRef.current);
        };
    }, []);

    return { sources };
};
