import { useState, useEffect, useCallback, useRef } from 'react';

export type DocInfo = {
    doc_id: string;
    name: string;
    chunk_count: number;
    status: string;
};

export const useKnowledgeBase = () => {
    const [documents, setDocuments] = useState<DocInfo[]>([]);
    const [uploading, setUploading] = useState(false);
    const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

    const fetchDocuments = useCallback(async () => {
        try {
            const res = await fetch('/api/kb/list');
            if (res.ok) {
                setDocuments(await res.json());
            }
        } catch (e) {
            console.error('Failed to list docs', e);
        }
    }, []);

    const uploadFile = async (file: File) => {
        setUploading(true);
        const formData = new FormData();
        formData.append('file', file);
        try {
            const res = await fetch('/api/kb/upload', {
                method: 'POST',
                body: formData,
            });
            if (res.ok) {
                await fetchDocuments();
            }
        } finally {
            setUploading(false);
        }
    };

    const deleteDocument = async (docId: string) => {
        await fetch('/api/kb/' + docId, { method: 'DELETE' });
        setDocuments(prev => prev.filter(d => d.doc_id !== docId));
    };

    // Initial fetch on mount
    useEffect(() => {
        fetchDocuments();
    }, [fetchDocuments]);

    // Manage polling: start when ingesting, stop when all done
    useEffect(() => {
        const hasIngesting = documents.some(d => d.status === 'ingesting');

        if (hasIngesting && !intervalRef.current) {
            // Start polling
            intervalRef.current = setInterval(() => {
                fetchDocuments();
            }, 3000);
        } else if (!hasIngesting && intervalRef.current) {
            // Stop polling — all done
            clearInterval(intervalRef.current);
            intervalRef.current = null;
        }
    }, [documents, fetchDocuments]);

    // Cleanup on unmount
    useEffect(() => {
        return () => {
            if (intervalRef.current) clearInterval(intervalRef.current);
        };
    }, []);

    return { documents, uploading, uploadFile, deleteDocument, refresh: fetchDocuments };
};
