import React from 'react';
import { BrainCircuit } from 'lucide-react';

interface ThoughtChainProps {
    thought: string;
}

export const ThoughtChain: React.FC<ThoughtChainProps> = ({ thought }) => {
    if (!thought) return null;

    return (
        <div className="flex gap-3 mb-4 animate-in fade-in slide-in-from-bottom-2">
            <div className="w-8 h-8 flex items-center justify-center shrink-0 text-muted-foreground/50">
                <BrainCircuit size={16} />
            </div>
            <div className="py-1.5">
                <p className="text-sm text-muted-foreground italic leading-relaxed">
                    {thought}
                </p>
            </div>
        </div>
    );
};
