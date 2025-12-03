import { useState, useRef, useEffect, useCallback } from 'react';
import { type PipelineState } from '../types';

export interface AgentEvent {
    type: 'thought_start' | 'tool_start' | 'tool_end' | 'agent_action' | 'agent_finish' | 'error' | 'state_update' | 'log';
    content?: string;
    tool?: string;
    input?: string;
    output?: string;
    log?: string;
    message?: string;
    state?: Partial<PipelineState>;
}

export interface ChatMessage {
    id: string;
    role: 'user' | 'agent';
    content: string;
    steps?: AgentEvent[]; // For agent messages, we store the stream of events
}

const INITIAL_STATE: PipelineState = {
    query: '',
    leads: [],
    status: 'idle',
    stats: {
        total_leads: 0,
        researched: 0,
        emails_drafted: 0
    }
};

export function useAgentChat() {
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [isProcessing, setIsProcessing] = useState(false);
    const [pipelineState, setPipelineState] = useState<PipelineState>(INITIAL_STATE);

    const socketRef = useRef<WebSocket | null>(null);
    const currentMessageIdRef = useRef<string | null>(null);

    const connect = useCallback(() => {
        if (socketRef.current?.readyState === WebSocket.OPEN) return;

        // In production, this URL should be configurable
        const ws = new WebSocket('ws://localhost:8000/ws/chat');

        ws.onopen = () => {
            console.log('✅ Connected to agent');
        };

        ws.onmessage = (event) => {
            const data: AgentEvent = JSON.parse(event.data);
            console.log('[WS MESSAGE]', data.type, data.tool || '');

            if (data.type === 'state_update' && data.state) {
                setPipelineState(prev => ({
                    ...prev,
                    ...data.state
                }));
                return;
            }

            setMessages(prev => {
                const newMessages = [...prev];
                const currentMsgIndex = newMessages.findIndex(m => m.id === currentMessageIdRef.current);

                if (currentMsgIndex === -1) return prev;

                const currentMsg = newMessages[currentMsgIndex];

                // Update the current message with the new event
                if (!currentMsg.steps) currentMsg.steps = [];

                // CHECK: Prevent duplicate events (React StrictMode in dev runs effects twice)
                const isDuplicate = currentMsg.steps.some(step =>
                    step.type === data.type &&
                    step.tool === data.tool &&
                    step.input === data.input &&
                    step.output === data.output
                );

                if (isDuplicate) {
                    console.log('[DUPLICATE DETECTED] Skipping:', data.type, data.tool || '');
                    return prev; // Skip duplicate event
                }

                // Process the event
                if (data.type === 'agent_finish') {
                    // Update the main content of the message
                    currentMsg.content = data.output || "";
                    setIsProcessing(false);
                    setPipelineState(prev => ({ ...prev, status: 'completed' }));
                } else if (data.type === 'log') {
                    // Add log to steps
                    currentMsg.steps.push(data);
                } else {
                    // Add all other events to steps
                    currentMsg.steps.push(data);
                }

                return newMessages;
            });
        };

        ws.onclose = () => {
            console.log('Disconnected from agent');
            setIsProcessing(false);
        };

        ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            setIsProcessing(false);
        };

        socketRef.current = ws;
    }, []);

    useEffect(() => {
        connect();
        return () => {
            socketRef.current?.close();
        };
    }, [connect]);

    const sendMessage = useCallback((content: string) => {
        if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) {
            console.error('WebSocket not connected');
            return;
        }

        // Add user message
        const userMsgId = Date.now().toString();
        setMessages(prev => [...prev, { id: userMsgId, role: 'user', content }]);

        // Add placeholder agent message
        const agentMsgId = (Date.now() + 1).toString();
        currentMessageIdRef.current = agentMsgId;
        setMessages(prev => [...prev, { id: agentMsgId, role: 'agent', content: '', steps: [] }]);

        setIsProcessing(true);
        setPipelineState(prev => ({ ...prev, status: 'running', query: content }));
        socketRef.current.send(content);
    }, []);

    return {
        messages,
        sendMessage,
        isProcessing,
        pipelineState
    };
}
