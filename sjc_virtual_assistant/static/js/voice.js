// Voice features: speech-to-text (SpeechRecognition) and text-to-speech (SpeechSynthesis).
// The browser only converts speech <-> text. Answers still come from the Flask rule-based chatbot.
const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
const synth = window.speechSynthesis;
const micBtn = document.getElementById("micBtn");
const voiceModeBtn = document.getElementById("voiceModeBtn");
const stopBtn = document.getElementById("stopBtn");
const autoSpeakEl = document.getElementById("autoSpeak");
const langEl = document.getElementById("langSelect");

let recognition = null;
let listening = false;      // true while a microphone session is open (prevents two at once)
let voiceMode = false;      // continuous conversation on/off
let heardSomething = false;

if (!SpeechRec) {
  micBtn.disabled = true; voiceModeBtn.disabled = true;
  setStatus("Voice input is not supported in this browser. Please type your question (Chrome or Edge support voice).");
}
if (!synth) { autoSpeakEl.disabled = true; }

// ---------- speech output ----------
function pickVoice(lang) {
  const voices = synth.getVoices();
  const prefix = lang.slice(0, 2);
  return voices.find(v => v.lang === lang) || voices.find(v => v.lang.toLowerCase().startsWith(prefix)) || null;
}

function speakResponse(text) {
  if (!synth) { afterSpeaking(); return; }
  stopSpeaking(false);
  const lang = langEl.value;
  const voice = pickVoice(lang);
  if (!voice && lang.startsWith("ta")) {            // never pretend Tamil works if no voice is installed
    setStatus("No Tamil voice is installed on this device, so the answer was not read aloud.");
    afterSpeaking();
    return;
  }
  const u = new SpeechSynthesisUtterance(text.replace(/\nSource:.*$/s, ""));   // do not read the URL
  u.lang = lang;
  if (voice) u.voice = voice;
  u.onstart = () => { setOrbState("speaking"); setStatus("Speaking..."); };
  u.onend = afterSpeaking;
  u.onerror = afterSpeaking;
  synth.speak(u);
}

function stopSpeaking(callAfter = true) {
  if (synth && (synth.speaking || synth.pending)) {
    synth.onvoiceschanged = null;
    synth.cancel();
  }
  if (callAfter) { setOrbState("idle"); setStatus("Stopped."); }
}

function afterSpeaking() {
  setOrbState("idle");
  if (voiceMode) setTimeout(startListening, 500);   // listen again only AFTER speech has finished
  else setStatus("Type a question or press the microphone.");
}

// ---------- speech input ----------
function startListening() {
  if (!SpeechRec || listening || (synth && synth.speaking)) return;
  recognition = new SpeechRec();
  recognition.lang = langEl.value;
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  heardSomething = false;
  recognition.onstart = () => {
    listening = true; micBtn.classList.add("listening");
    setOrbState("listening"); setStatus("Listening...");
  };
  recognition.onresult = e => {
    heardSomething = true;
    processVoiceInput(e.results[0][0].transcript);
  };
  recognition.onerror = e => {
    if (e.error === "not-allowed" || e.error === "service-not-allowed") {
      disableVoiceMode();
      showVoiceError("Microphone permission was denied. Allow it in the browser settings, or type your question.");
    } else if (e.error === "no-speech") {
      setStatus("I did not hear anything.");
    } else if (e.error !== "aborted") {
      showVoiceError("Voice recognition problem (" + e.error + "). You can type your question instead.");
    }
  };
  recognition.onend = () => {
    listening = false; micBtn.classList.remove("listening");
    if (!heardSomething && voiceMode && orbEl.dataset.state !== "error") setTimeout(startListening, 800);  // silence: try again
    else if (!heardSomething && orbEl.dataset.state === "listening") setOrbState("idle");
  };
  try { recognition.start(); } catch (err) { listening = false; }
}

function stopListening() {
  if (recognition && listening) recognition.abort();
  listening = false; micBtn.classList.remove("listening");
}

function processVoiceInput(text) {
  inputEl.value = text;      // show the recognised words in the input box
  sendMessage(text);         // then send them like a typed question
}

function showVoiceError(msg) {
  setOrbState("error"); setStatus(msg);
  setTimeout(() => { if (orbEl.dataset.state === "error") setOrbState("idle"); }, 4000);
}

// ---------- voice assistant mode ----------
function enableVoiceMode() {
  voiceMode = true;
  voiceModeBtn.classList.add("active"); stopBtn.hidden = false;
  startListening();
}
function disableVoiceMode() {
  voiceMode = false;
  voiceModeBtn.classList.remove("active"); stopBtn.hidden = true;
  stopListening(); stopSpeaking(false);
  setOrbState("idle"); setStatus("Voice mode stopped. You can keep typing.");
}

// Called by script.js after each answer
window.handleReply = function (text, row) {
  if (synth) {
    const btn = document.createElement("button");
    btn.className = "speak"; btn.textContent = "Replay"; btn.title = "Read this answer aloud";
    btn.addEventListener("click", () => speakResponse(text));
    row.appendChild(btn);
  }
  if (voiceMode || autoSpeakEl.checked) speakResponse(text);
  else if (voiceMode) afterSpeaking();
};
window.stopSpeaking = stopSpeaking;

micBtn.addEventListener("click", () => { if (listening) stopListening(); else startListening(); });
voiceModeBtn.addEventListener("click", () => { voiceMode ? disableVoiceMode() : enableVoiceMode(); });
stopBtn.addEventListener("click", disableVoiceMode);
window.addEventListener("beforeunload", () => { stopListening(); if (synth) synth.cancel(); });
if (synth) synth.getVoices();   // some browsers load the voice list lazily
