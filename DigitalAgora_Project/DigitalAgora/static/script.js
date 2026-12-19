const fileInput = document.getElementById("pdf-file");
const fileLabel = document.getElementById("file-label");
const uploadForm = document.getElementById("upload-form");
const uploadStatus = document.getElementById("upload-status");
const uploadButton = document.getElementById("upload-button");
const summaryBox = document.getElementById("summary");
const askForm = document.getElementById("ask-form");
const questionInput = document.getElementById("question");
const chatLog = document.getElementById("chat-log");
const quizButton = document.getElementById("quiz-button");
const quizStatus = document.getElementById("quiz-status");
const quizArea = document.getElementById("quiz-area");

function setStatus(element, message, isError = false) {
  element.textContent = message;
  element.classList.toggle("error", isError);
}

function addChatMessage(message, who) {
  const bubble = document.createElement("div");
  bubble.className = who === "user" ? "user-message" : "assistant-message";
  bubble.textContent = message;
  chatLog.appendChild(bubble);
  chatLog.scrollTop = chatLog.scrollHeight;
}

fileInput.addEventListener("change", () => {
  fileLabel.textContent = fileInput.files.length ? fileInput.files[0].name : "Choose a PDF to get started";
});

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!fileInput.files.length) {
    setStatus(uploadStatus, "Please choose a PDF first.", true);
    return;
  }
  const formData = new FormData();
  formData.append("pdf", fileInput.files[0]);
  uploadButton.disabled = true;
  uploadButton.textContent = "Reading your PDF...";
  setStatus(uploadStatus, "Uploading and asking Gemini to summarize your document...");
  try {
    const response = await fetch("/api/upload", { method: "POST", body: formData });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Upload failed.");
    summaryBox.textContent = data.summary;
    setStatus(uploadStatus, data.message);
    chatLog.innerHTML = "";
    addChatMessage("Your document is ready. Ask me anything about it!", "assistant");
    quizArea.innerHTML = '<div class="empty-state compact">Create a new quiz whenever you are ready.</div>';
  } catch (error) {
    setStatus(uploadStatus, error.message, true);
  } finally {
    uploadButton.disabled = false;
    uploadButton.innerHTML = 'Upload &amp; summarize <span>→</span>';
  }
});

askForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (!question) return;
  addChatMessage(question, "user");
  questionInput.value = "";
  const waiting = document.createElement("div");
  waiting.className = "assistant-message";
  waiting.textContent = "Thinking...";
  chatLog.appendChild(waiting);
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Question failed.");
    waiting.textContent = data.answer;
  } catch (error) {
    waiting.textContent = error.message;
  }
  chatLog.scrollTop = chatLog.scrollHeight;
});

quizButton.addEventListener("click", async () => {
  quizButton.disabled = true;
  quizButton.textContent = "Creating questions...";
  setStatus(quizStatus, "Generating five questions from your PDF...");
  quizArea.innerHTML = "";
  try {
    const response = await fetch("/api/quiz", { method: "POST" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Quiz generation failed.");
    data.questions.forEach((item, index) => {
      const card = document.createElement("section");
      card.className = "quiz-question";
      const heading = document.createElement("h3");
      heading.textContent = `${index + 1}. ${item.question}`;
      card.appendChild(heading);

      item.choices.forEach((choice, choiceIndex) => {
        const option = document.createElement("div");
        option.className = "choice";
        option.textContent = `${String.fromCharCode(65 + choiceIndex)}. ${choice}`;
        card.appendChild(option);
      });

      const reveal = document.createElement("button");
      reveal.className = "button secondary reveal";
      reveal.type = "button";
      reveal.textContent = "Reveal answer";
      const answer = document.createElement("div");
      answer.className = "answer";
      answer.textContent = `Correct answer: ${item.correct_answer}\n${item.explanation}`;
      reveal.addEventListener("click", () => {
        answer.classList.toggle("visible");
        reveal.textContent = answer.classList.contains("visible") ? "Hide answer" : "Reveal answer";
      });
      card.appendChild(reveal);
      card.appendChild(answer);
      quizArea.appendChild(card);
    });
    setStatus(quizStatus, "Your five questions are ready.");
  } catch (error) {
    setStatus(quizStatus, error.message, true);
  } finally {
    quizButton.disabled = false;
    quizButton.innerHTML = 'Create my quiz <span>✦</span>';
  }
});
