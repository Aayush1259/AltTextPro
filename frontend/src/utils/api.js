// Backend address comes from the environment (see frontend/.env.example).
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const processImage = async (form) => {
    let response;
    try {
        response = await fetch(`${API_URL}/api/process-image`, { method: 'POST', body: form });
    } catch {
        throw new Error('Could not reach the description service. Check your connection and try again.');
    }
    const data = await response.json().catch(() => null);
    if (!response.ok || !data) {
        throw new Error(data?.error || 'Something went wrong. Please try again.');
    }
    return data;
};
