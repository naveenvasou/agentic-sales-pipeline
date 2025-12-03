import React, { useState, useRef, useEffect } from 'react';
import { Send, Sparkles } from 'lucide-react';
import { type ChatMessage, type AgentEvent } from '../hooks/useAgentChat';
import { MessageBubble } from './MessageBubble';
import { ToolStep } from './ToolStep';
import { ThoughtChain } from './ThoughtChain';

interface ChatInterfaceProps {
    messages: ChatMessage[];
    sendMessage: (content: string) => void;
    isProcessing: boolean;
}

export const ChatInterface: React.FC<ChatInterfaceProps> = ({ messages, sendMessage, isProcessing }) => {
    const [input, setInput] = useState('');
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim() || isProcessing) return;

        sendMessage(input);
        setInput('');
    };

    // Helper to group tool start/end events
    const renderAgentSteps = (steps: AgentEvent[]) => {
        const renderedSteps: React.ReactNode[] = [];
        const thoughts: React.ReactNode[] = [];

        // DEBUG LOGGING
        console.log('=== RENDERING AGENT STEPS ===');
        console.log('Total steps:', steps.length);
        steps.forEach((step, i) => console.log(`  Step ${i}:`, step.type, step.tool || ''));

        // Process events to pair tool_start with tool_end
        // Each tool should appear as a single UI component that transitions from 'running' to 'completed'

        const processedTools: { name: string; input: string; output?: string; status: 'running' | 'completed' | 'error' }[] = [];

        steps.forEach((step, index) => {
            if (step.type === 'thought_start' && step.content) {
                thoughts.push(<ThoughtChain key={`thought-${index}`} thought={step.content} />);
            }
            else if (step.type === 'agent_action' && step.log) {
                const thoughtMatch = step.log.match(/Thought: (.*)/);
                if (thoughtMatch) {
                    thoughts.push(<ThoughtChain key={`thought-log-${index}`} thought={thoughtMatch[1]} />);
                }
            }
            else if (step.type === 'tool_start') {
                console.log(`[${index}] Adding tool_start:`, step.tool);
                processedTools.push({
                    name: step.tool || 'Unknown',
                    input: step.input || '',
                    status: 'running'
                });
            }
            else if (step.type === 'tool_end') {
                console.log(`[${index}] Processing tool_end`);
                // Find the last tool with 'running' status and mark it as completed
                for (let i = processedTools.length - 1; i >= 0; i--) {
                    if (processedTools[i].status === 'running') {
                        console.log(`  -> Updating tool at index ${i}:`, processedTools[i].name);
                        processedTools[i].output = step.output;
                        processedTools[i].status = 'completed';
                        break; // Only update the first match (most recent running tool)
                    }
                }
            }
        });

        // DEBUG: Show processed tools
        console.log('Processed tools:', processedTools.length);
        processedTools.forEach((tool, i) => console.log(`  Tool ${i}:`, tool.name, tool.status));
        console.log('=========================');

        // Convert processed tools to components
        processedTools.forEach((tool, idx) => {
            renderedSteps.push(
                <ToolStep
                    key={`tool-${idx}`}
                    toolName={tool.name}
                    input={tool.input}
                    output={tool.output}
                    status={tool.status}
                />
            );
        });

        return (
            <div className="space-y-2">
                {thoughts.length > 0 && (
                    <details className="group">
                        <summary className="flex items-center gap-2 text-xs font-medium text-muted-foreground cursor-pointer hover:text-foreground transition-colors select-none">
                            <span className="group-open:hidden">Show Agent Thoughts</span>
                            <span className="hidden group-open:inline">Hide Agent Thoughts</span>
                        </summary>
                        <div className="mt-2 pl-2 border-l-2 border-border/50 space-y-2">
                            {thoughts}
                        </div>
                    </details>
                )}
                <div className="space-y-2">
                    {renderedSteps}
                </div>
            </div>
        );
    };

    return (
        <div className="flex flex-col h-full bg-background text-foreground font-sans selection:bg-primary/20">
            {/* Header */}
            <header className="h-14 border-b border-border/40 flex items-center px-6 bg-background/80 backdrop-blur-sm sticky top-0 z-10">
                <div className="flex items-center gap-2 text-primary font-semibold tracking-tight">
                    <Sparkles size={18} />
                    <span>Agentic Sales Pipeline</span>
                </div>
            </header>

            {/* Chat Area */}
            <main className="flex-1 overflow-y-auto p-4 md:p-6 lg:p-8">
                <div className="max-w-3xl mx-auto space-y-6">
                    {messages.length === 0 && (
                        <div className="flex flex-col items-center justify-center h-[60vh] text-center space-y-4 animate-in fade-in zoom-in-95 duration-500">
                            <div className="w-16 h-16 bg-primary/5 rounded-2xl flex items-center justify-center mb-4">
                                <Sparkles size={32} className="text-primary" />
                            </div>
                            <h2 className="text-2xl font-semibold tracking-tight">How can I help you today?</h2>
                            <p className="text-muted-foreground max-w-md">
                                I can research companies, find leads, and enrich contact information.
                            </p>
                        </div>
                    )}

                    {messages.map((msg) => (
                        <div key={msg.id} className="animate-in fade-in slide-in-from-bottom-4 duration-500">
                            {msg.role === 'user' ? (
                                <MessageBubble role="user" content={msg.content} />
                            ) : (
                                <div className="flex flex-col gap-2">
                                    {/* Agent Steps (Thoughts & Tools) */}
                                    {msg.steps && msg.steps.length > 0 && (
                                        <div className="ml-12 mb-2 space-y-2">
                                            {renderAgentSteps(msg.steps)}
                                        </div>
                                    )}

                                    {/* Final Response */}
                                    {msg.content && (
                                        <MessageBubble role="agent" content={msg.content} />
                                    )}

                                    {/* Loading Indicator if processing and no content yet */}
                                    {isProcessing && !msg.content && msg.id === messages[messages.length - 1].id && (
                                        <div className="ml-12 flex items-center gap-2 text-sm text-muted-foreground animate-pulse">
                                            <div className="w-2 h-2 bg-primary/40 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                                            <div className="w-2 h-2 bg-primary/40 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                                            <div className="w-2 h-2 bg-primary/40 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    ))}
                    <div ref={messagesEndRef} />
                </div>
            </main>

            {/* Input Area */}
            <footer className="p-4 md:p-6 bg-background/80 backdrop-blur-sm">
                <div className="max-w-3xl mx-auto">
                    <form onSubmit={handleSubmit} className="relative group">
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            placeholder="Ask me to find leads..."
                            className="w-full bg-muted/50 border border-border/50 rounded-2xl pl-4 pr-12 py-3.5 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary/50 transition-all placeholder:text-muted-foreground/50"
                            disabled={isProcessing}
                        />
                        <button
                            type="submit"
                            disabled={!input.trim() || isProcessing}
                            className="absolute right-2 top-1/2 -translate-y-1/2 p-2 bg-primary text-primary-foreground rounded-xl hover:opacity-90 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-sm"
                        >
                            <Send size={18} />
                        </button>
                    </form>
                    <div className="text-center mt-2">
                        <p className="text-[10px] text-muted-foreground/40">
                            AI can make mistakes. Please verify important information.
                        </p>
                    </div>
                </div>
            </footer>
        </div>
    );
};
