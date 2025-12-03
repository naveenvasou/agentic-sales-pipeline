export interface Lead {
    id?: number;
    name: string;
    domain: string;
    status: 'pending' | 'researching' | 'researched' | 'outreach_ready' | 'completed' | 'failed';
    email?: string;
    outreach_status?: 'pending' | 'drafted' | 'sent';
    outreach_email?: {
        subject: string;
        body: string;
    };
    research_summary?: string;
}

export interface PipelineState {
    query: string;
    leads: Lead[];
    status: 'idle' | 'running' | 'completed' | 'error';
    stats: {
        total_leads: number;
        researched: number;
        emails_drafted: number;
    };
}
