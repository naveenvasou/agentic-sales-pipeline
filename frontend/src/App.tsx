import React from 'react';
import { ChatInterface } from './components/ChatInterface';
import { Sidebar } from './components/Sidebar';
import { useAgentChat } from './hooks/useAgentChat';
import { Terminal, Shield, Activity } from 'lucide-react';

function App() {
    const { messages, sendMessage, isProcessing, pipelineState } = useAgentChat();

    // Flatten all steps for the logs
    const allSteps = messages.flatMap(m => m.steps || []);

    return (
        <div className="flex h-screen w-full bg-background overflow-hidden">
            {/* Sidebar - Left Side */}
            <Sidebar state={pipelineState} isOpen={true} />

            {/* Main Chat Area - Center */}
            <div className="flex-1 flex flex-col min-w-0 border-r border-border/40">
                <ChatInterface
                    messages={messages}
                    sendMessage={sendMessage}
                    isProcessing={isProcessing}
                />
            </div>

            {/* Right Panel - Agent Status & Logs */}
            {/* <div className="w-[400px] bg-muted/5 flex flex-col">
                <div className="p-6 border-b border-border/40 bg-background/50 backdrop-blur-sm">
                    <div className="flex items-center justify-between mb-4">
                        <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">Active Agent</h2>
                        <div className={`flex items-center gap-2 px-2 py-1 rounded-full text-xs font-medium ${pipelineState.status === 'running'
                            ? 'bg-blue-500/10 text-blue-600'
                            : 'bg-slate-100 text-slate-600'
                            }`}>
                            <Activity size={12} className={pipelineState.status === 'running' ? 'animate-pulse' : ''} />
                            <span className="capitalize">{pipelineState.status}</span>
                        </div>
                    </div>

                    <div className="bg-card border border-border/50 rounded-xl p-4 shadow-sm space-y-4">
                        <div className="flex items-center gap-3">
                            <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center text-primary">
                                <Shield size={24} />
                            </div>
                            <div>
                                <h3 className="font-semibold text-foreground">Lead Researcher</h3>
                                <p className="text-xs text-muted-foreground">Deep research & enrichment</p>
                            </div>
                        </div>

                        <div className="grid grid-cols-3 gap-2 pt-2">
                            <div className="bg-muted/30 rounded-lg p-2 text-center">
                                <div className="text-[10px] text-muted-foreground uppercase tracking-wide">Leads</div>
                                <div className="text-lg font-semibold text-foreground">{pipelineState.stats.total_leads}</div>
                            </div>
                            <div className="bg-muted/30 rounded-lg p-2 text-center">
                                <div className="text-[10px] text-muted-foreground uppercase tracking-wide">Done</div>
                                <div className="text-lg font-semibold text-foreground">{pipelineState.stats.researched}</div>
                            </div>
                            <div className="bg-muted/30 rounded-lg p-2 text-center">
                                <div className="text-[10px] text-muted-foreground uppercase tracking-wide">Emails</div>
                                <div className="text-lg font-semibold text-foreground">{pipelineState.stats.emails_drafted}</div>
                            </div>
                        </div>
                    </div>
                </div>

                <div className="flex-1 flex flex-col min-h-0 bg-black/95 text-green-400 font-mono text-xs">
                    <div className="px-4 py-2 border-b border-white/10 flex items-center justify-between bg-white/5">
                        <div className="flex items-center gap-2">
                            <Terminal size={14} />
                            <span className="font-medium">Live Execution Logs</span>
                        </div>
                        <span className="text-[10px] opacity-50">{allSteps.length} events</span>
                    </div>

                    <div className="flex-1 overflow-y-auto p-4 space-y-2 scrollbar-thin scrollbar-thumb-white/20 scrollbar-track-transparent">
                        {allSteps.length === 0 ? (
                            <div className="h-full flex flex-col items-center justify-center text-white/20 space-y-2">
                                <Terminal size={32} />
                                <p>Waiting for agent activity...</p>
                            </div>
                        ) : (
                            allSteps.map((step, idx) => (
                                <div key={idx} className="group flex gap-3 items-start border-l-2 border-transparent hover:border-green-500/50 pl-2 transition-colors">
                                    <span className="opacity-30 shrink-0 select-none">
                                        {(idx + 1).toString().padStart(3, '0')}
                                    </span>
                                    <div className="break-all">
                                        <span className={`font-bold ${step.type === 'error' ? 'text-red-400' :
                                            step.type === 'tool_start' ? 'text-blue-400' :
                                                step.type === 'tool_end' ? 'text-purple-400' :
                                                    step.type === 'thought_start' ? 'text-yellow-400' :
                                                        step.type === 'log' ? 'text-gray-500' :
                                                            'text-white/80'
                                            }`}>
                                            {step.type.toUpperCase().replace('_', ' ')}
                                        </span>
                                        {step.tool && (
                                            <span className="ml-2 text-white/60 bg-white/10 px-1 rounded">
                                                {step.tool}
                                            </span>
                                        )}
                                        <div className="mt-1 text-white/50 pl-2 border-l border-white/10">
                                            {step.input && <div><span className="opacity-50">&gt;</span> {step.input}</div>}
                                            {step.output && <div><span className="opacity-50">&lt;</span> {step.output}</div>}
                                            {step.content && <div>{step.content}</div>}
                                            {step.log && step.type === 'log' && <div className="text-white/40 font-mono text-[10px]">{step.log}</div>}
                                            {step.log && step.type !== 'log' && <div>{step.log}</div>}
                                        </div>
                                    </div>
                                </div>
                            ))
                        )}
                    </div>
                </div>
            </div> */}
        </div>
    );
}

export default App;
