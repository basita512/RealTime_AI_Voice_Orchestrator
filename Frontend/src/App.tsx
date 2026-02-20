import { useState, useEffect } from 'react';
import {
    LiveKitRoom,
    RoomAudioRenderer,
    useRoomContext,
} from '@livekit/components-react';
import { CallControl } from './components/CallControl';
import { TranscriptPanel } from './components/TranscriptPanel';
import { RagSourcesPanel } from './components/RagSourcesPanel';
import { KnowledgeBase } from './components/KnowledgeBase';
import { PromptEditor } from './components/PromptEditor';
import { fetchToken } from './hooks/useLiveKit';

import { RoomEvent } from 'livekit-client';

const LIVEKIT_URL = "wss://voice-agent-assignment-n822ecxs.livekit.cloud";

// Forces user to enable audio before agent greeting plays.
// Shows a banner immediately on connect; dismisses once audio is confirmed ready.
function AudioUnlockBanner() {
    const room = useRoomContext();
    // Start as true — always show until confirmed unlocked
    const [audioBlocked, setAudioBlocked] = useState(true);

    const tryUnlock = async () => {
        try {
            await room.startAudio();
        } catch (_) { /* ignore */ }
        // Check actual state after attempt
        setAudioBlocked(!room.canPlaybackAudio);
    };

    useEffect(() => {
        if (!room) return;
        // Attempt immediately — works on desktop Chrome after prior interaction
        tryUnlock();

        const onAudioStatusChange = () => {
            setAudioBlocked(!room.canPlaybackAudio);
        };
        room.on(RoomEvent.AudioPlaybackStatusChanged, onAudioStatusChange);
        return () => { room.off(RoomEvent.AudioPlaybackStatusChanged, onAudioStatusChange); };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [room]);

    if (!audioBlocked) return null;

    return (
        <div
            onClick={tryUnlock}
            className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/70 cursor-pointer backdrop-blur-sm"
        >
            <div className="bg-background border border-border rounded-2xl p-8 text-center shadow-2xl max-w-sm animate-in fade-in zoom-in-95 duration-200">
                <div className="text-4xl mb-3">🔊</div>
                <p className="text-lg font-semibold mb-1">Click to Enable Audio</p>
                <p className="text-sm text-muted-foreground">Required by browser before the agent can speak</p>
                <div className="mt-4 px-6 py-2 bg-primary rounded-full text-white text-sm font-medium inline-block">
                    Enable Audio
                </div>
            </div>
        </div>
    );
}


export default function App() {
    const [token, setToken] = useState("");

    // Each browser session gets a unique room so a fresh agent is dispatched every time.
    // sessionStorage persists across page refreshes within same tab, but clears on tab close.
    const getRoomId = () => {
        let id = sessionStorage.getItem("lk_room_id");
        if (!id) {
            id = "room-" + Math.random().toString(36).substring(2, 10);
            sessionStorage.setItem("lk_room_id", id);
        }
        return id;
    };

    const connect = async () => {
        try {
            const roomId = getRoomId();
            const t = await fetchToken(roomId, "user-" + Math.random().toString(36).substring(7));
            setToken(t);
        } catch (e) {
            console.error(e);
        }
    };

    const disconnect = () => {
        // Clear room ID so next connect spawns a fresh room + fresh agent
        sessionStorage.removeItem("lk_room_id");
        setToken("");
    };



    if (!token) {
        return (
            <Layout
                connected={false}
                onConnect={connect}
                onDisconnect={disconnect}
                children={<div className="flex h-full items-center justify-center text-muted-foreground">Connect to start</div>}
            />
        );
    }

    return (
        <LiveKitRoom
            token={token}
            serverUrl={LIVEKIT_URL}
            connect={true}
            audio={true}
            video={false}
            onDisconnected={disconnect}
        >
            <AudioUnlockBanner />
            <RoomAudioRenderer />
            <Layout
                connected={true}
                onConnect={connect}
                onDisconnect={disconnect}
                children={<ActiveSessionContent />}
            />
        </LiveKitRoom>
    );
}

function Layout({ connected, onConnect, onDisconnect, children }: any) {
    return (
        <div className="w-screen h-screen bg-background text-foreground overflow-hidden flex flex-col font-sans">
            <header className="h-16 border-b border-border flex items-center px-6 justify-between bg-background/50 backdrop-blur-md sticky top-0 z-50">
                <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-primary to-purple-600 flex items-center justify-center">
                        <span className="font-bold text-white text-lg">AI</span>
                    </div>
                    <h1 className="font-bold text-xl tracking-tight">Voice Agent <span className="text-muted-foreground font-normal text-base ml-1">RAG Demo</span></h1>
                </div>
                <CallControl
                    connected={connected}
                    onConnect={onConnect}
                    onDisconnect={onDisconnect}
                />
            </header>
            <main className="flex-1 overflow-hidden p-6 max-h-[calc(100vh-4rem)]">
                {children}
            </main>
        </div>
    );
}

function ActiveSessionContent() {
    return (
        <div className="grid grid-cols-12 gap-6 h-full">
            <div className="col-span-3 flex flex-col gap-6 h-full overflow-hidden">
                <div className="h-1/2 min-h-0"><PromptEditor /></div>
                <div className="h-1/2 min-h-0"><KnowledgeBase /></div>
            </div>
            <div className="col-span-4 h-full min-h-0"><RagSourcesPanel /></div>
            <div className="col-span-5 h-full min-h-0"><TranscriptPanel /></div>
        </div>
    );
}
