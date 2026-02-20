import { useState, useEffect, useRef, useCallback } from 'react';
import { Save, RefreshCw, Terminal, CheckCircle2, Circle } from 'lucide-react';

type SaveState = 'idle' | 'saving' | 'saved';

export const PromptEditor = () => {
    const [prompt, setPrompt] = useState('');
    const [savedPrompt, setSavedPrompt] = useState('');  // last value successfully saved
    const [loading, setLoading] = useState(false);
    const [saveState, setSaveState] = useState<SaveState>('idle');
    const savedTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

    // A change exists if the editor value differs from the last saved value
    const isDirty = prompt !== savedPrompt;

    useEffect(() => {
        fetchPrompt();
    }, []);

    const fetchPrompt = async () => {
        setLoading(true);
        try {
            const res = await fetch('/api/prompt');
            if (res.ok) {
                const data = await res.json();
                setPrompt(data.text);
                setSavedPrompt(data.text);  // loaded from disk = "saved" baseline
            }
        } finally {
            setLoading(false);
        }
    };

    const savePrompt = useCallback(async () => {
        if (saveState === 'saving' || !isDirty) return;

        setSaveState('saving');
        try {
            const res = await fetch('/api/prompt', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: prompt }),
            });
            if (res.ok) {
                setSavedPrompt(prompt);  // update baseline
                setSaveState('saved');
                // Revert to idle after 2 seconds
                if (savedTimerRef.current) clearTimeout(savedTimerRef.current);
                savedTimerRef.current = setTimeout(() => setSaveState('idle'), 2000);
            } else {
                setSaveState('idle');
            }
        } catch {
            setSaveState('idle');
        }
    }, [prompt, saveState, isDirty]);

    // Ctrl+S / Cmd+S shortcut
    useEffect(() => {
        const handler = (e: KeyboardEvent) => {
            if ((e.ctrlKey || e.metaKey) && e.key === 's') {
                e.preventDefault();
                savePrompt();
            }
        };
        window.addEventListener('keydown', handler);
        return () => window.removeEventListener('keydown', handler);
    }, [savePrompt]);

    // Cleanup timer on unmount
    useEffect(() => () => {
        if (savedTimerRef.current) clearTimeout(savedTimerRef.current);
    }, []);

    const saveLabel =
        saveState === 'saving' ? 'Saving...' :
            saveState === 'saved' ? 'Saved!' : 'Save';

    const saveIcon =
        saveState === 'saving' ? <RefreshCw size={12} className="animate-spin" /> :
            saveState === 'saved' ? <CheckCircle2 size={12} /> :
                <Save size={12} />;

    const saveClass =
        saveState === 'saved' ? 'bg-green-600 hover:bg-green-700 text-white' :
            !isDirty ? 'bg-secondary text-muted-foreground cursor-not-allowed opacity-50' :
                'bg-primary hover:bg-primary/90 text-primary-foreground';

    return (
        <div className="h-full flex flex-col bg-secondary/30 rounded-xl border border-border overflow-hidden">
            {/* Header */}
            <div className="p-4 border-b border-border flex items-center justify-between">
                <div className="flex items-center gap-2">
                    <h2 className="font-semibold text-lg flex items-center gap-2">
                        <Terminal size={18} className="text-primary" />
                        System Prompt
                    </h2>
                    {/* Unsaved-changes indicator dot */}
                    {isDirty && saveState !== 'saving' && (
                        <Circle size={8} className="fill-amber-400 text-amber-400" />
                    )}
                </div>
                <div className="flex items-center gap-2">
                    <button
                        onClick={fetchPrompt}
                        className="p-1.5 hover:bg-secondary rounded text-muted-foreground hover:text-foreground transition-colors"
                        title="Reload from disk"
                    >
                        <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
                    </button>
                    <button
                        onClick={savePrompt}
                        disabled={saveState === 'saving' || !isDirty}
                        title={isDirty ? 'Save (Ctrl+S)' : 'No unsaved changes'}
                        className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded transition-colors ${saveClass}`}
                    >
                        {saveIcon}
                        {saveLabel}
                    </button>
                </div>
            </div>

            {/* Hint bar — only shown when dirty */}
            {isDirty && (
                <div className="px-4 py-1.5 bg-amber-500/10 border-b border-amber-500/20 text-xs text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                    <Circle size={6} className="fill-current" />
                    Unsaved changes · press <kbd className="px-1 py-0.5 bg-amber-500/10 rounded font-mono">Ctrl+S</kbd> to save
                </div>
            )}

            {/* Textarea */}
            <div className="flex-1 p-0 relative">
                <textarea
                    className="w-full h-full bg-background p-4 text-xs font-mono resize-none focus:outline-none focus:ring-1 focus:ring-primary/20 text-foreground/80 leading-relaxed"
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    spellCheck={false}
                    placeholder="Enter your system prompt here…"
                />
            </div>

            {/* Footer: char count */}
            <div className="px-4 py-1.5 border-t border-border flex items-center justify-end gap-3 text-[10px] text-muted-foreground">
                <span>{prompt.length} chars</span>
            </div>
        </div>
    );
};
