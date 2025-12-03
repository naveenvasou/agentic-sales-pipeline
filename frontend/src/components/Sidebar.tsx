import React, { useState } from 'react';
import {
    LayoutDashboard,
    Users,
    Mail,
    CheckCircle2,
    Loader2,
    AlertCircle,
    ChevronDown,
    ChevronRight,
    FileText
} from 'lucide-react';
import { type PipelineState, type Lead } from '../types';

interface SidebarProps {
    state: PipelineState;
    isOpen: boolean;
}

export const Sidebar: React.FC<SidebarProps> = ({ state, isOpen }) => {
    const [expandedLeadIdx, setExpandedLeadIdx] = useState<number | null>(null);

    if (!isOpen) return null;

    const toggleLead = (idx: number) => {
        setExpandedLeadIdx(expandedLeadIdx === idx ? null : idx);
    };

    const getStatusIcon = (status: Lead['status']) => {
        switch (status) {
            case 'researching':
                return <Loader2 size={14} className="animate-spin text-blue-500" />;
            case 'outreach_ready':
            case 'completed':
                return <CheckCircle2 size={14} className="text-green-500" />;
            case 'failed':
                return <AlertCircle size={14} className="text-red-500" />;
            default:
                return <div className="w-3.5 h-3.5 rounded-full border-2 border-muted" />;
        }
    };

    return (
        <div className="w-80 border-r border-border/40 bg-muted/10 h-full flex flex-col backdrop-blur-sm">
            {/* Header */}
            <div className="h-14 border-b border-border/40 flex items-center px-4 gap-2 font-medium text-sm text-foreground/80">
                <LayoutDashboard size={16} />
                <span>Pipeline State</span>
            </div>

            {/* Content */}
            <div className="flex-1 overflow-y-auto p-4 space-y-6">

                {/* Stats Grid */}
                <div className="grid grid-cols-2 gap-3">
                    <div className="bg-background border border-border/50 rounded-lg p-3 space-y-1 shadow-sm">
                        <div className="text-xs text-muted-foreground flex items-center gap-1.5">
                            <Users size={12} />
                            Leads Found
                        </div>
                        <div className="text-xl font-semibold">{state.stats.total_leads}</div>
                    </div>
                    <div className="bg-background border border-border/50 rounded-lg p-3 space-y-1 shadow-sm">
                        <div className="text-xs text-muted-foreground flex items-center gap-1.5">
                            <Mail size={12} />
                            Emails Drafted
                        </div>
                        <div className="text-xl font-semibold">{state.stats.emails_drafted}</div>
                    </div>
                </div>

                {/* Leads List */}
                <div className="space-y-3">
                    <div className="text-xs font-medium text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                        <Users size={12} />
                        Leads Processing
                    </div>

                    {state.leads.length === 0 ? (
                        <div className="text-sm text-muted-foreground text-center py-8 border border-dashed border-border/50 rounded-lg">
                            Waiting for leads...
                        </div>
                    ) : (
                        <div className="space-y-2">
                            {state.leads.map((lead, idx) => (
                                <div
                                    key={idx}
                                    className={`bg-background border border-border/50 rounded-lg shadow-sm transition-all overflow-hidden ${expandedLeadIdx === idx ? 'ring-1 ring-primary/20' : 'hover:border-primary/20'
                                        }`}
                                >
                                    <div
                                        className="p-3 flex items-center justify-between cursor-pointer"
                                        onClick={() => toggleLead(idx)}
                                    >
                                        <div className="min-w-0 flex-1 flex items-center gap-2">
                                            {expandedLeadIdx === idx ? <ChevronDown size={14} className="text-muted-foreground" /> : <ChevronRight size={14} className="text-muted-foreground" />}
                                            <div className="min-w-0">
                                                <div className="font-medium text-sm truncate">{lead.name}</div>
                                                <div className="text-xs text-muted-foreground truncate">{lead.domain}</div>
                                            </div>
                                        </div>
                                        <div className="flex items-center gap-2 pl-2">
                                            {getStatusIcon(lead.status)}
                                        </div>
                                    </div>

                                    {/* Expanded Details */}
                                    {expandedLeadIdx === idx && (
                                        <div className="px-3 pb-3 pt-0 space-y-3 border-t border-border/40 bg-muted/5">

                                            {/* Email Info */}
                                            {lead.email && (
                                                <div className="mt-2 text-xs">
                                                    <span className="text-muted-foreground">Email: </span>
                                                    <span className="font-mono text-foreground">{lead.email}</span>
                                                </div>
                                            )}

                                            {/* Research Summary */}
                                            {lead.research_summary && (
                                                <div className="space-y-1">
                                                    <div className="text-[10px] uppercase tracking-wide text-muted-foreground flex items-center gap-1">
                                                        <FileText size={10} /> Research
                                                    </div>
                                                    <div className="text-xs text-foreground/80 leading-relaxed bg-muted/20 p-2 rounded">
                                                        {lead.research_summary}
                                                    </div>
                                                </div>
                                            )}

                                            {/* Outreach Email */}
                                            {lead.outreach_email && (
                                                <div className="space-y-1">
                                                    <div className="text-[10px] uppercase tracking-wide text-muted-foreground flex items-center gap-1">
                                                        <Mail size={10} /> Draft Email
                                                    </div>
                                                    <div className="text-xs bg-muted/20 p-2 rounded space-y-2 border border-border/20">
                                                        <div className="font-semibold text-foreground">{lead.outreach_email.subject}</div>
                                                        <div className="text-foreground/70 whitespace-pre-wrap font-mono text-[10px] leading-relaxed">
                                                            {lead.outreach_email.body}
                                                        </div>
                                                    </div>
                                                </div>
                                            )}

                                            {!lead.outreach_email && !lead.research_summary && (
                                                <div className="text-xs text-muted-foreground italic py-1">
                                                    No additional details available yet.
                                                </div>
                                            )}
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            </div>

            {/* Footer Status */}
            <div className="p-3 border-t border-border/40 bg-background/50 text-xs text-muted-foreground flex justify-between items-center">
                <span>Status:</span>
                <span className={`font-medium ${state.status === 'running' ? 'text-blue-500' : ''}`}>
                    {state.status.toUpperCase()}
                </span>
            </div>
        </div>
    );
};
