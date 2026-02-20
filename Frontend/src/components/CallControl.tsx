import { useState, useCallback, useEffect } from 'react';
import { useLocalParticipant } from '@livekit/components-react';
import { Mic, MicOff, Phone, PhoneOff } from 'lucide-react';

type Props = {
    connected: boolean;
    onConnect: () => void;
    onDisconnect: () => void;
};

export const CallControl = ({ connected, onConnect, onDisconnect }: Props) => {
    return (
        <div className="flex items-center gap-4 bg-secondary p-4 rounded-lg shadow-lg">
            <div className="flex flex-col">
                <span className="text-xs uppercase text-muted-foreground font-bold tracking-wider">Status</span>
                <div className="flex items-center gap-2">
                    <div className={`w-2.5 h-2.5 rounded-full ${connected ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
                    <span className="text-sm font-medium">{connected ? 'Live' : 'Disconnected'}</span>
                </div>
            </div>

            <div className="h-8 w-[1px] bg-border mx-2" />

            {connected ? (
                <ActiveCallControls onDisconnect={onDisconnect} />
            ) : (
                <button
                    onClick={onConnect}
                    className="flex items-center gap-2 px-6 py-2 bg-primary hover:bg-primary/90 text-white rounded-full font-medium transition-all shadow-lg hover:shadow-primary/25"
                >
                    <Phone size={18} />
                    <span>Start Call</span>
                </button>
            )}
        </div>
    );
};

const ActiveCallControls = ({ onDisconnect }: { onDisconnect: () => void }) => {
    const { localParticipant } = useLocalParticipant();
    const [isMuted, setIsMuted] = useState(false);

    // Enable microphone immediately on mount (LiveKitRoom audio={true} only
    // grants permission — we must explicitly publish the track)
    useEffect(() => {
        if (localParticipant) {
            localParticipant.setMicrophoneEnabled(true)
                .then(() => setIsMuted(false))
                .catch(err => console.error('Failed to enable mic:', err));
        }
    }, [localParticipant]);

    const toggleMute = useCallback(() => {
        if (localParticipant) {
            const newMuted = !isMuted;
            localParticipant.setMicrophoneEnabled(!newMuted)
                .catch(err => console.error('toggleMute failed:', err));
            setIsMuted(newMuted);
        }
    }, [localParticipant, isMuted]);

    return (
        <>
            <button
                onClick={toggleMute}
                className={`p-3 rounded-full transition-colors ${isMuted ? 'bg-red-500/20 text-red-500 hover:bg-red-500/30' : 'bg-secondary hover:bg-secondary/80'
                    }`}
            >
                {isMuted ? <MicOff size={20} /> : <Mic size={20} />}
            </button>

            <button
                onClick={onDisconnect}
                className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-full font-medium transition-colors"
            >
                <PhoneOff size={18} />
                <span>End Call</span>
            </button>
        </>
    );
};
