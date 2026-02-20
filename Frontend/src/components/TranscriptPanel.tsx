import { useTranscript } from '../hooks/useTranscript';
import { MessageSquare, User, Bot } from 'lucide-react';
import { useEffect, useRef } from 'react';

export const TranscriptPanel = () => {
    const { transcripts } = useTranscript();
    const bottomRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [transcripts]);

    return (
        <div className="h-full flex flex-col bg-secondary/30 rounded-xl border border-border overflow-hidden">
            <div className="p-4 border-b border-border">
                <h2 className="font-semibold text-lg flex items-center gap-2">
                    <MessageSquare size={18} className="text-primary" />
                    Live Transcript
                </h2>
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {transcripts.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-full text-muted-foreground text-center opacity-60">
                        <p className="text-sm">No conversation yet.</p>
                    </div>
                ) : (
                    transcripts.map((t, i) => (
                        <div key={i} className={`flex gap-3 ${t.speaker === 'user' ? 'justify-end' : 'justify-start'}`}>

                            {t.speaker === 'agent' && (
                                <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center shrink-0">
                                    <Bot size={16} className="text-white" />
                                </div>
                            )}

                            <div
                                className={`max-w-[80%] px-4 py-2.5 rounded-2xl text-sm leading-relaxed transition-opacity ${t.speaker === 'user'
                                        ? 'bg-primary text-primary-foreground rounded-tr-none'
                                        : 'bg-background border border-border rounded-tl-none'
                                    } ${!t.isFinal ? 'opacity-60 italic' : ''}`}
                            >
                                {t.text}
                            </div>

                            {t.speaker === 'user' && (
                                <div className="w-8 h-8 rounded-full bg-secondary flex items-center justify-center shrink-0">
                                    <User size={16} />
                                </div>
                            )}
                        </div>
                    ))
                )}
                <div ref={bottomRef} />
            </div>
        </div>
    );
};
