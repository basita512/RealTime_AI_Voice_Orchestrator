import { Trash2, FileText, Upload } from 'lucide-react';
import { useKnowledgeBase } from '../hooks/useKnowledgeBase';

export const KnowledgeBase = () => {
    const { documents, uploading, uploadFile, deleteDocument } = useKnowledgeBase();

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files?.[0]) {
            uploadFile(e.target.files[0]);
        }
    };

    return (
        <div className="h-full flex flex-col bg-secondary/30 rounded-xl border border-border overflow-hidden">
            <div className="p-4 border-b border-border flex items-center justify-between">
                <h2 className="font-semibold text-lg flex items-center gap-2">
                    <FileText size={18} className="text-primary" />
                    Knowledge Base
                </h2>
                <label className="cursor-pointer px-3 py-1.5 bg-primary text-primary-foreground text-sm font-medium rounded-md hover:bg-primary/90 transition-colors flex items-center gap-2">
                    {uploading ? (
                        <span className="animate-pulse">Uploading...</span>
                    ) : (
                        <>
                            <Upload size={14} />
                            <span>Upload PDF</span>
                        </>
                    )}
                    <input type="file" className="hidden" accept=".pdf,.docx,.txt" onChange={handleFileChange} disabled={uploading} />
                </label>
            </div>

            <div className="flex-1 overflow-y-auto p-2 space-y-2">
                {documents.length === 0 ? (
                    <div className="h-full flex flex-col items-center justify-center text-muted-foreground p-8 text-center">
                        <Upload size={32} className="mb-2 opacity-50" />
                        <p className="text-sm">No documents found.</p>
                        <p className="text-xs">Upload a PDF to give the agent context.</p>
                    </div>
                ) : (
                    documents.map((doc) => (
                        <div
                            key={doc.doc_id}
                            className="flex items-center justify-between p-3 bg-background rounded-lg border border-border/50 group hover:border-border transition-colors"
                        >
                            <div className="flex items-center gap-3 overflow-hidden">
                                <div className="w-8 h-8 rounded bg-primary/10 flex items-center justify-center shrink-0">
                                    <FileText size={16} className="text-primary" />
                                </div>
                                <div className="min-w-0">
                                    <p className="text-sm font-medium truncate">{doc.name}</p>
                                    {doc.status === 'ingesting' ? (
                                        <p className="text-xs text-amber-500 animate-pulse">Ingesting...</p>
                                    ) : doc.status === 'error' ? (
                                        <p className="text-xs text-destructive">Ingestion Failed</p>
                                    ) : (
                                        <p className="text-xs text-muted-foreground">{doc.chunk_count} chunks</p>
                                    )}
                                </div>
                            </div>
                            <button
                                onClick={() => deleteDocument(doc.doc_id)}
                                className="p-2 text-muted-foreground hover:text-destructive hover:bg-destructive/10 rounded transition-colors opacity-0 group-hover:opacity-100"
                                title="Delete document"
                            >
                                <Trash2 size={16} />
                            </button>
                        </div>
                    ))
                )}
            </div>
        </div>
    );
};
