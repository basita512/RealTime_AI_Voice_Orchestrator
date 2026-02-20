
export const useLiveKit = () => {
    // Logic mostly handled by LiveKit components, but we can wrap token fetching here
    // or use the useToken hook directly in the component tree.
    // For this architecture, we'll keep it simple and use standard components.
    return {};
};

// Helper to fetch token
export const fetchToken = async (room: string, identity: string) => {
    const response = await fetch('/api/livekit/token', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ room, identity }),
    });
    if (!response.ok) throw new Error('Failed to fetch token');
    return (await response.json()).token;
};
