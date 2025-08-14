const startBtn = document.getElementById('start-btn');
const stopBtn = document.getElementById('stop-btn');
const sendBtn = document.getElementById('send-btn');
const muteBtn = document.getElementById('mute-btn');
const textInput = document.getElementById('text-input');
const chatMessages = document.getElementById('chat-messages');
const userVideo = document.getElementById('user-video');

let socket;
let mediaRecorder;
let localStream;
let audioContext;
let audioWorkletNode;
let isMuted = false;

// Audio response handling
let audioQueue = [];
let isPlayingResponse = false;
let currentAudioSource = null;

// Video capture variables
let videoCanvas;
let videoContext;
let videoInterval;

const setupWebSocket = () => {
    socket = new WebSocket(`ws://${window.location.host}/api/v1/ws`);

    socket.onopen = () => {
        console.log("WebSocket connection established");
        // Load voices when connection is established
        if ('speechSynthesis' in window) {
            speechSynthesis.getVoices();
        }
    };

    socket.onmessage = (event) => {
        try {
            // Try to parse as JSON first
            const data = JSON.parse(event.data);
            
            if (data.type === "user_message") {
                // User transcription or text message
                addMessage(data.message, 'user');
            } else if (data.type === "ai_transcription") {
                // AI response transcription (what the AI "said")
                addMessage(data.message, 'buddy');
            } else if (data.type === "audio_response") {
                // Real audio response from Gemini Live API
                playAudioResponse(data.data);
            } else if (data.error) {
                console.error("Server error:", data.error);
                addMessage("Error: " + data.error, 'buddy');
            }
        } catch (e) {
            // If it's not JSON, treat as plain text (backward compatibility)
            const message = event.data;
            addMessage(message, 'buddy');
        }
    };

    socket.onclose = () => {
        console.log("WebSocket connection closed");
    };

    socket.onerror = (error) => {
        console.error("WebSocket error:", error);
    };
};

const addMessage = (text, sender) => {
    const messageElement = document.createElement('div');
    messageElement.classList.add('message', `${sender}-message`);
    messageElement.textContent = text;
    chatMessages.appendChild(messageElement);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    // Don't use TTS for AI responses since we get real audio from Gemini Live
    // TTS is only for fallback cases
};

const playAudioResponse = async (base64AudioData) => {
    if (isMuted) return;
    
    try {
        if (!audioContext) {
            audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: 24000
            });
        }

        // Decode base64 audio data
        const binaryString = atob(base64AudioData);
        const bytes = new Uint8Array(binaryString.length);
        for (let i = 0; i < binaryString.length; i++) {
            bytes[i] = binaryString.charCodeAt(i);
        }

        // Convert PCM to Float32Array
        const pcmData = new Int16Array(bytes.buffer);
        const float32Data = new Float32Array(pcmData.length);
        for (let i = 0; i < pcmData.length; i++) {
            float32Data[i] = pcmData[i] / 32768.0;
        }

        // Add to audio queue
        audioQueue.push(float32Data);
        
        // Start playing if not already playing
        if (!isPlayingResponse) {
            playNextInQueue();
        }
        
    } catch (error) {
        console.error("Error playing audio response:", error);
    }
};

const playNextInQueue = async () => {
    if (audioQueue.length === 0 || isPlayingResponse) return;
    
    try {
        isPlayingResponse = true;
        const float32Data = audioQueue.shift();
        
        // Create audio buffer
        const audioBuffer = audioContext.createBuffer(1, float32Data.length, 24000);
        audioBuffer.getChannelData(0).set(float32Data);
        
        // Create and configure audio source
        currentAudioSource = audioContext.createBufferSource();
        currentAudioSource.buffer = audioBuffer;
        currentAudioSource.connect(audioContext.destination);
        
        currentAudioSource.onended = () => {
            isPlayingResponse = false;
            currentAudioSource = null;
            // Play next in queue
            if (audioQueue.length > 0) {
                playNextInQueue();
            }
        };
        
        currentAudioSource.start();
        
    } catch (error) {
        console.error("Error playing audio:", error);
        isPlayingResponse = false;
        currentAudioSource = null;
        // Try next in queue
        if (audioQueue.length > 0) {
            playNextInQueue();
        }
    }
};

const toggleMute = () => {
    isMuted = !isMuted;
    muteBtn.textContent = isMuted ? '🔇 Unmute Audio' : '🔊 Mute Audio';
    
    if (isMuted) {
        // Stop current audio playback
        if (currentAudioSource) {
            currentAudioSource.stop();
            currentAudioSource = null;
        }
        isPlayingResponse = false;
        audioQueue = []; // Clear queue
        speechSynthesis.cancel(); // Stop any TTS fallback
    }
};

// Video capture functions
const setupVideoCapture = () => {
    // Create canvas for video capture
    videoCanvas = document.createElement('canvas');
    videoContext = videoCanvas.getContext('2d');
    
    // Start capturing video frames every second
    videoInterval = setInterval(captureAndSendVideoFrame, 1000);
};

const captureAndSendVideoFrame = () => {
    if (!userVideo || !videoCanvas || !videoContext || !socket || socket.readyState !== WebSocket.OPEN) {
        return;
    }
    
    // Set canvas size to match video
    videoCanvas.width = userVideo.videoWidth || 640;
    videoCanvas.height = userVideo.videoHeight || 480;
    
    // Draw current video frame to canvas
    videoContext.drawImage(userVideo, 0, 0, videoCanvas.width, videoCanvas.height);
    
    // Convert to base64 and send to backend
    videoCanvas.toBlob((blob) => {
        if (blob) {
            const reader = new FileReader();
            reader.onload = () => {
                const base64Data = reader.result.split(',')[1]; // Remove data:image/jpeg;base64, prefix
                
                // Send as JSON message to backend
                const message = {
                    type: 'media_chunk',
                    data: base64Data,
                    mime_type: 'image/jpeg'
                };
                
                try {
                    socket.send(JSON.stringify(message));
                    console.log("📷 Sent video frame to backend");
                } catch (error) {
                    console.error("Error sending video frame:", error);
                }
            };
            reader.readAsDataURL(blob);
        }
    }, 'image/jpeg', 0.8);
};

const stopVideoCapture = () => {
    if (videoInterval) {
        clearInterval(videoInterval);
        videoInterval = null;
    }
};


const startStreaming = async () => {
    try {
        localStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        userVideo.srcObject = localStream;

        setupWebSocket();

        // Setup video capture
        setupVideoCapture();

        audioContext = new (window.AudioContext || window.webkitAudioContext)({
            sampleRate: 16000
        });
        
        await audioContext.audioWorklet.addModule('/assets/audio-processor.js');
        
        const mediaStreamSource = audioContext.createMediaStreamSource(localStream);
        
        audioWorkletNode = new AudioWorkletNode(audioContext, 'audio-processor');
        
        audioWorkletNode.port.onmessage = (event) => {
            const pcmData = event.data;
            if (socket && socket.readyState === WebSocket.OPEN) {
                socket.send(pcmData);
            }
        };

        mediaStreamSource.connect(audioWorkletNode);
        audioWorkletNode.connect(audioContext.destination);


        startBtn.disabled = true;
        stopBtn.disabled = false;

    } catch (error) {
        console.error("Error starting stream:", error);
        alert("Could not start video/audio stream. Please check permissions.");
    }
};


const stopStreaming = () => {
    // Stop video capture
    stopVideoCapture();
    
    if (localStream) {
        localStream.getTracks().forEach(track => track.stop());
    }
    if (socket) {
        socket.close();
    }
    if (audioContext) {
        audioContext.close();
    }

    userVideo.srcObject = null;
    startBtn.disabled = false;
    stopBtn.disabled = true;
};

const sendTextMessage = () => {
    const message = textInput.value.trim();
    if (message && socket && socket.readyState === WebSocket.OPEN) {
        addMessage(message, 'user');
        socket.send(message);
        textInput.value = '';
    }
};

startBtn.addEventListener('click', startStreaming);
stopBtn.addEventListener('click', stopStreaming);
sendBtn.addEventListener('click', sendTextMessage);
muteBtn.addEventListener('click', toggleMute);

textInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        sendTextMessage();
    }
});
