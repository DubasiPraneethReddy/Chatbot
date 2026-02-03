function sendMessage() {
    const input = document.getElementById("messageInput");
    const fileInput = document.getElementById("fileInput");
    const chatBody = document.getElementById("chatBody");

    const formData = new FormData();
    formData.append("message", input.value);
    if (fileInput.files.length > 0) {
        formData.append("file", fileInput.files[0]);
        addMessage("📎 " + fileInput.files[0].name, "user-msg");
    }

    addMessage(input.value, "user-msg");
    input.value = "";
    fileInput.value = "";

    fetch("/chat", {
        method: "POST",
        body: formData
    })
    .then(res => res.json())
    .then(data => typeBotMessage(data.reply));
}

function addMessage(text, cls) {
    const div = document.createElement("div");
    div.className = cls;
    div.innerText = text;
    chatBody.appendChild(div);
    chatBody.scrollTop = chatBody.scrollHeight;
}

function typeBotMessage(text) {
    const div = document.createElement("div");
    div.className = "bot-msg";
    chatBody.appendChild(div);

    let i = 0;
    const t = setInterval(() => {
        div.innerText += text[i];
        i++;
        chatBody.scrollTop = chatBody.scrollHeight;
        if (i >= text.length) clearInterval(t);
    }, 15);
}
