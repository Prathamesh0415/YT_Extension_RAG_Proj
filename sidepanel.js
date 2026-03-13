document.addEventListener('DOMContentLoaded', () => {
  const chatContainer = document.getElementById('chat-container');
  const userInput = document.getElementById('user-input');
  const sendBtn = document.getElementById('send-btn');
  const statusDot = document.getElementById('status-indicator');

  let currentVideoId = null;

  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    const url = tabs[0].url;
    if (url && url.includes('youtube.com/watch')) {
      const urlParams = new URLSearchParams(new URL(url).search);
      currentVideoId = urlParams.get('v');
      statusDot.classList.add('active');
    } else {
      appendMessage('bot', 'Please open a YouTube video to start chatting.');
      userInput.disabled = true;
      sendBtn.disabled = true;
    }
  });

  const sendMessage = async () => {
    const text = userInput.value.trim();
    if (!text || !currentVideoId) return;

    appendMessage('user', text);
    userInput.value = '';

    const loadingId = appendMessage('bot', 'Thinking...');

    try {
      // 3. TODO: Send 'text' and 'currentVideoId' to your RAG Backend here!
      // Example of how the fetch request will look:
      /*
      const response = await fetch('http://localhost:8000/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ video_id: currentVideoId, question: text })
      });
      const data = await response.json();
      updateMessage(loadingId, data.answer);
      */

      // Simulated delay for testing the UI before backend is built
      setTimeout(() => {
        updateMessage(loadingId, "This is a placeholder response from the backend. Your RAG system will replace this soon!");
      }, 1500);

    } catch (error) {
      updateMessage(loadingId, "Error connecting to backend.");
    }
  };

  sendBtn.addEventListener('click', sendMessage);
  userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
  });

  function appendMessage(sender, text) {
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message', sender);
    const id = 'msg-' + Date.now();
    messageDiv.id = id;
    messageDiv.textContent = text;
    chatContainer.appendChild(messageDiv);
    chatContainer.scrollTop = chatContainer.scrollHeight;
    return id;
  }

  function updateMessage(id, newText) {
    const messageDiv = document.getElementById(id);
    if (messageDiv) {
      messageDiv.textContent = newText;
      chatContainer.scrollTop = chatContainer.scrollHeight;
    }
  }
});