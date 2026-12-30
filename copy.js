// Enhancement only: every command is readable and selectable without this file.
(function () {
  var said = document.getElementById("said");

  function select(node) {
    var range = document.createRange();
    range.selectNodeContents(node);
    var picked = window.getSelection();
    picked.removeAllRanges();
    picked.addRange(range);
  }

  document.querySelectorAll(".cmd").forEach(function (box) {
    var code = box.querySelector("code");
    var button = document.createElement("button");
    var timer;
    button.type = "button";
    button.className = "copy";
    button.textContent = "Copy";
    button.setAttribute("aria-label", "Copy: " + code.textContent.split("\n")[0]);

    function report(label, message) {
      button.textContent = label;
      said.textContent = message;
      clearTimeout(timer);
      timer = setTimeout(function () {
        button.textContent = "Copy";
        said.textContent = "";
      }, 2000);
    }

    button.addEventListener("click", function () {
      var write = navigator.clipboard
        ? navigator.clipboard.writeText(code.textContent)
        : Promise.reject(new Error("no clipboard"));
      write.then(function () {
        report("Copied", "Copied to clipboard");
      }, function () {
        select(code);
        report("Selected", "Text selected. Press Control or Command C to copy");
      });
    });
    box.appendChild(button);
  });
})();
