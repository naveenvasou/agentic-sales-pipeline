import React, { useState } from 'react';
import { ChevronDown, ChevronRight, Loader2, CheckCircle2, Terminal } from 'lucide-react';
import { cn } from '../lib/utils';

interface ToolStepProps {
    toolName: string;
    input: string;
    output?: string;
    status: 'running' | 'completed' | 'error';
}

export const ToolStep: React.FC<ToolStepProps> = ({ toolName, input, output, status }) => {
    const [isExpanded, setIsExpanded] = useState(false);

    return (
        <div className="mb-3 border border-border/50 rounded-lg overflow-hidden bg-card/50">
            <div
                className="flex items-center justify-between p-3 cursor-pointer hover:bg-muted/30 transition-colors"
                onClick={() => setIsExpanded(!isExpanded)}
            >
                <div className="flex items-center gap-3 overflow-hidden">
                    <div className={cn(
                        "w-6 h-6 rounded-md flex items-center justify-center shrink-0",
                        status === 'running' ? "bg-blue-500/10 text-blue-500" :
                            status === 'completed' ? "bg-green-500/10 text-green-500" :
                                "bg-red-500/10 text-red-500"
                    )}>
                        {status === 'running' ? <Loader2 size={14} className="animate-spin" /> :
                            status === 'completed' ? <CheckCircle2 size={14} /> :
                                <Terminal size={14} />}
                    </div>

                    <div className="flex flex-col min-w-0">
                        <span className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
                            Used {toolName}
                        </span>
                        <span className="text-sm truncate text-foreground/80 font-mono">
                            {input}
                        </span>
                    </div>
                </div>

                <div className="text-muted-foreground">
                    {isExpanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                </div>
            </div>

            {isExpanded && output && (
                <div className="p-3 bg-muted/30 border-t border-border/50 font-mono text-xs overflow-x-auto">
                    <pre className="whitespace-pre-wrap text-muted-foreground">
                        {output}
                    </pre>
                </div>
            )}
        </div>
    );
};
