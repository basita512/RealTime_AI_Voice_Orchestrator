import { useState, useEffect } from 'react';
import { useRoomContext } from '@livekit/components-react';
import { RoomEvent, ParticipantEvent, DataPacket_Kind, RemoteParticipant, TranscriptionSegment, Participant } from 'livekit-client';

export type TranscriptItem = {
    id: string;
    speaker: 'agent' | 'user';
    text: string;
    isFinal: boolean;
    timestamp: number;
};

export const useTranscript = () => {
    const room = useRoomContext();
    const [transcripts, setTranscripts] = useState<TranscriptItem[]>([]);

    const upsertSegments = (events: TranscriptionSegment[], speaker: 'agent' | 'user') => {
        setTranscripts(prev => {
            const updated = [...prev];
            events.forEach(segment => {
                const idx = updated.findIndex(t => t.id === segment.id);
                const item: TranscriptItem = {
                    id: segment.id,
                    speaker,
                    text: segment.text,
                    isFinal: segment.final,
                    timestamp: segment.firstReceivedTime,
                };
                if (idx !== -1) {
                    updated[idx] = item;
                } else {
                    updated.push(item);
                }
            });
            return updated.sort((a, b) => a.timestamp - b.timestamp);
        });
    };

    useEffect(() => {
        if (!room) return;

        // Room-level handler: fires for ALL participants' transcriptions.
        // localParticipant = browser user, remoteParticipant = agent.
        const handleRoomTranscription = (
            events: TranscriptionSegment[],
            participant?: Participant
        ) => {
            const isLocal = participant === room.localParticipant;
            console.log('[Transcript] RoomEvent.TranscriptionReceived', {
                count: events.length,
                isLocalParticipant: isLocal,
                participantIdentity: participant?.identity,
                texts: events.map(e => e.text),
            });
            const speaker = isLocal ? 'user' : 'agent';
            upsertSegments(events, speaker);
        };

        // Local participant handler: captures partial/interim user transcripts in real-time.
        const handleLocalTranscription = (events: TranscriptionSegment[]) => {
            console.log('[Transcript] LocalParticipant.TranscriptionReceived', events.map(e => e.text));
            upsertSegments(events, 'user');
        };

        const handleData = (payload: Uint8Array, _participant?: RemoteParticipant, _kind?: DataPacket_Kind) => {
            try {
                new TextDecoder().decode(payload);
            } catch (e) {
                console.error('Error decoding data:', e);
            }
        };

        room.on(RoomEvent.DataReceived, handleData);
        room.on(RoomEvent.TranscriptionReceived, handleRoomTranscription);
        room.localParticipant.on(ParticipantEvent.TranscriptionReceived, handleLocalTranscription);

        return () => {
            room.off(RoomEvent.DataReceived, handleData);
            room.off(RoomEvent.TranscriptionReceived, handleRoomTranscription);
            room.localParticipant.off(ParticipantEvent.TranscriptionReceived, handleLocalTranscription);
        };
    }, [room]);

    return { transcripts };
};
