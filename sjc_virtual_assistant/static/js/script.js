// Chat logic: sends text to Flask /chat and shows the reply. Voice lives in voice.js.
const messagesEl = document.getElementById("messages");
const inputEl = document.getElementById("userInput");
const typingEl = document.getElementById("typing");
const orbEl = document.getElementById("orb");
const statusEl = document.getElementById("status");

function setOrbState(state) { orbEl.dataset.state = state; }   // idle | listening | processing | speaking | error
function setStatus(text) { statusEl.textContent = text; }

function addMessage(text, who) {
  const row = document.createElement("div");
  row.className = "msg " + who;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;                       // textContent keeps user text safe from HTML injection
  row.appendChild(bubble);
  messagesEl.appendChild(row);
  messagesEl.scrollTop = messagesEl.scrollHeight;  // scroll to newest message
  return row;
}

async function sendMessage(text) {
  text = (text || "").trim();
  if (!text) return;
  addMessage(text, "user");
  inputEl.value = "";
  typingEl.hidden = false;
  setOrbState("processing");
  setStatus("Thinking...");
  let reply;
  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text })
    });
    const data = await res.json();
    reply = data.response;
  } catch (err) {
    reply = "I could not reach the server. Please check your connection and try again.";
  }
  typingEl.hidden = true;
  const row = addMessage(reply, "bot");
  setOrbState("idle");
  setStatus("Type a question or press the microphone.");
  if (window.handleReply) window.handleReply(reply, row);   // voice.js adds speaker button / speaks
}

document.getElementById("sendBtn").addEventListener("click", () => sendMessage(inputEl.value));
inputEl.addEventListener("keydown", e => { if (e.key === "Enter") sendMessage(inputEl.value); });
document.querySelectorAll(".qcard").forEach(card => {
  card.addEventListener("click", () => {
    document.getElementById("chat").scrollIntoView({ behavior: "smooth" });
    sendMessage(card.dataset.q);
  });
});
document.getElementById("clearBtn").addEventListener("click", () => {
  if (window.stopSpeaking) window.stopSpeaking();
  messagesEl.innerHTML = "";
  addMessage("Chat cleared. Ask me anything about SJC.", "bot");
});
