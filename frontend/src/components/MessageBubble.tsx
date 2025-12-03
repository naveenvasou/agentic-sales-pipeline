import React, { useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import { cn } from '../lib/utils';
import { User, Bot } from 'lucide-react';
import { LeadResultsTable } from './LeadResultsTable';

interface MessageBubbleProps {
    role: 'user' | 'agent';
    content: string;
}

// Helper function to detect and parse JSON lead data
function parseLeadData(content: string): { companies: any[]; total?: number } | null {
    try {
        // Try to find JSON in the content
        const jsonMatch = content.match(/\{[\s\S]*"companies"[\s\S]*\}/);
        if (!jsonMatch) return null;

        const parsed = JSON.parse(jsonMatch[0]);

        // Validate structure
        if (parsed.companies && Array.isArray(parsed.companies)) {
            return parsed;
        }
        return null;
    } catch {
        return null;
    }
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ role, content }) => {
    const isUser = role === 'user';

    // Parse lead data if it's an agent message
    const leadData = useMemo(() => {
        if (!isUser && content) {
            return parseLeadData(content);
        }
        return null;
    }, [isUser, content]);

    return (
        <div className={cn("flex w-full mb-6", isUser ? "justify-end" : "justify-start")}>
            <div className={cn("flex max-w-[80%] gap-3", isUser ? "flex-row-reverse" : "flex-row")}>
                <div className={cn(
                    "w-8 h-8 rounded-full flex items-center justify-center shrink-0",
                    isUser ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"
                )}>
                    {isUser ? <User size={16} /> : <Bot size={16} />}
                </div>

                <div className={cn(
                    "px-4 py-3 rounded-2xl text-sm leading-relaxed break-words whitespace-pre-wrap",
                    isUser
                        ? "bg-primary text-primary-foreground rounded-tr-none"
                        : "bg-muted/50 text-foreground rounded-tl-none border border-border/50"
                )}>
                    {isUser ? (
                        <p>{content}</p>
                    ) : leadData ? (
                        // Render table for lead data
                        <LeadResultsTable companies={leadData.companies} total={leadData.total} />
                    ) : (
                        // Render markdown for regular text
                        <div className="prose prose-sm dark:prose-invert max-w-none">
                            <ReactMarkdown>{content}</ReactMarkdown>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};
