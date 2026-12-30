// Enquiry forms on the Hotels, Tours, Visa, About and Contact pages.
// The website does not store or send anything. These buttons open WhatsApp
// or the visitor's email app with the form filled in, and the visitor sends it.
// Without this file the buttons still open WhatsApp or email, just empty.
document.querySelectorAll("[data-enquiry]").forEach(function (form) {
  const message = form.querySelector("[data-form-message]");

  // "Full name: Mary Akol", one line per filled-in field.
  function formText() {
    const lines = [];
    form.querySelectorAll("[data-label]").forEach(function (field) {
      const value = field.value.trim();
      if (value) {
        const label = field.dataset.label.replace(" (optional)", "");
        lines.push(label + ": " + value);
      }
    });
    return lines.join("\n");
  }

  // Name, phone and any other required field must be filled in.
  function firstMissing() {
    const required = form.querySelectorAll("[required]");
    for (let i = 0; i < required.length; i++) {
      if (!required[i].value.trim()) return required[i];
    }
    return null;
  }

  form.querySelectorAll("[data-send]").forEach(function (button) {
    button.addEventListener("click", function (event) {
      event.preventDefault();
      const missing = firstMissing();
      if (missing) {
        message.textContent = "Please fill in " + missing.dataset.label.toLowerCase() + ".";
        message.hidden = false;
        missing.focus();
        return;
      }
      message.hidden = true;

      const subject = form.dataset.subject;
      const text = "Hello Jettofly, this is my " + subject.toLowerCase() + ".\n\n" + formText();

      if (button.dataset.send === "whatsapp") {
        window.open("https://wa.me/" + form.dataset.whatsapp + "?text=" + encodeURIComponent(text), "_blank");
      } else {
        window.location.href = "mailto:" + form.dataset.email +
          "?subject=" + encodeURIComponent(subject) +
          "&body=" + encodeURIComponent(text);
      }
    });
  });
});
