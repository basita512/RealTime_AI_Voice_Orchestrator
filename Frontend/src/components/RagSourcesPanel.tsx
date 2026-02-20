import { useRagSources } from '../hooks/useRagSources';
import { BookOpen, Search } from 'lucide-react';

export const RagSourcesPanel = () => {
    const { sources } = useRagSources();


    return (
        <div className="h-full flex flex-col bg-secondary/30 rounded-xl border border-border overflow-hidden">
            <div className="p-4 border-b border-border">
                <h2 className="font-semibold text-lg flex items-center gap-2">
                    <BookOpen size={18} className="text-primary" />
                    RAG Retrieval
                </h2>
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {sources.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-full text-muted-foreground text-center opacity-60">
                        <Search size={32} className="mb-2" />
                        <p className="text-sm">Waiting for queries...</p>
                        <p className="text-xs">Ask a question to see retrieval results.</p>
                    </div>
                ) : (
                    sources.map((event, idx) => (
                        <div key={idx} className="space-y-2">
                            <div className="flex items-start gap-3">
                                <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center shrink-0 mt-0.5">
                                    <span className="text-xs font-bold text-primary">Q</span>
                                </div>
                                <p className="text-sm font-medium italic text-foreground/90">"{event.query}"</p>
                            </div>

                            <div className="pl-9 space-y-2">
                                {event.chunks.map((chunk, cIdx) => (
                                    <div
                                        key={cIdx}
                                        className="bg-background border border-border rounded-md overflow-hidden text-xs"
                                    >
                                        <div className="flex items-center justify-between px-3 py-2 bg-secondary/20 border-b border-border/50">
                                            <div className="flex items-center gap-2">
                                                <span className="font-semibold text-primary">{chunk.doc_name}</span>
                                                {chunk.page && <span className="text-muted-foreground">p.{chunk.page}</span>}
                                            </div>
                                            <div className="flex items-center gap-3">
                                                <span className="text-[10px] bg-secondary px-1.5 py-0.5 rounded text-muted-foreground">
                                                    CE: {chunk.ce_score.toFixed(2)}
                                                </span>
                                            </div>
                                        </div>
                                        <div className="p-3 text-muted-foreground leading-relaxed">
                                            {chunk.text}
                                        </div>
                                    </div>
                                ))}
                            </div>

                            {idx < sources.length - 1 && <div className="h-px bg-border/50 w-full my-4" />}
                        </div>
                    ))
                )}
            </div>
        </div>
    );
};
