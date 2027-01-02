// Country picker: a dropdown with a flag next to each country, and a search box.
//
// It sits on top of a normal <select>, which still holds the value the form
// sends. If JavaScript is off, the normal dropdown shows instead.
// A select becomes a picker when it has data-flags="/static/flags/", and each
// of its options has data-flag="ss" (the flag file name).

var pickerCount = 0;

document.querySelectorAll("select[data-flags]").forEach(function (select) {
  setUpPicker(select);
});

function setUpPicker(select) {
  pickerCount += 1;
  var listId = "country-list-" + pickerCount;
  var flagFolder = select.dataset.flags;
  var fieldLabel = labelText(select);

  // The button that shows the chosen country.
  var wrapper = document.createElement("div");
  wrapper.className = "country-picker";
  var button = document.createElement("button");
  button.type = "button";
  button.className = "picker-button";
  button.setAttribute("aria-haspopup", "listbox");
  button.setAttribute("aria-expanded", "false");
  var buttonFlag = document.createElement("img");
  buttonFlag.alt = "";
  var buttonText = document.createElement("span");
  button.appendChild(buttonFlag);
  button.appendChild(buttonText);

  // The list that opens below it, with a search box at the top.
  var panel = document.createElement("div");
  panel.className = "picker-panel";
  panel.hidden = true;
  var search = document.createElement("input");
  search.type = "search";
  search.className = "picker-search";
  search.placeholder = "Search";
  search.setAttribute("aria-label", "Search " + fieldLabel.toLowerCase());
  search.setAttribute("aria-controls", listId);
  search.autocomplete = "off";
  var list = document.createElement("ul");
  list.className = "picker-list";
  list.id = listId;
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", fieldLabel);
  var empty = document.createElement("li");
  empty.className = "picker-empty";
  empty.textContent = "No country found";
  empty.hidden = true;

  // Short lists, such as phone codes, do not need a search box.
  var longList = select.options.length > 10;
  if (longList) {
    panel.appendChild(search);
  }
  panel.appendChild(list);
  wrapper.appendChild(button);
  wrapper.appendChild(panel);
  select.hidden = true;
  select.insertAdjacentElement("afterend", wrapper);

  // One list item for each option of the select.
  var items = [];
  Array.prototype.forEach.call(select.options, function (option, index) {
    var item = document.createElement("li");
    if (option.disabled) {
      item.className = "picker-divider";
      item.setAttribute("role", "separator");
      list.appendChild(item);
      return;
    }
    if (option.value === "") {
      return;
    }
    item.id = listId + "-" + index;
    item.setAttribute("role", "option");
    item.dataset.value = option.value;
    var flag = document.createElement("img");
    flag.src = flagFolder + option.dataset.flag + ".svg";
    flag.alt = "";
    flag.loading = "lazy";
    var name = document.createElement("span");
    name.textContent = option.textContent;
    item.appendChild(flag);
    item.appendChild(name);
    item.addEventListener("click", function () {
      choose(item);
    });
    list.appendChild(item);
    items.push(item);
  });
  list.appendChild(empty);

  var active = null;

  function showChoice() {
    var option = select.options[select.selectedIndex];
    if (option && option.value) {
      buttonFlag.src = flagFolder + option.dataset.flag + ".svg";
      buttonFlag.hidden = false;
      buttonText.textContent = option.textContent;
      button.setAttribute("aria-label", fieldLabel + ", " + option.textContent);
    } else {
      buttonFlag.hidden = true;
      buttonText.textContent = option ? option.textContent : "Select";
      button.setAttribute("aria-label", fieldLabel + ", not chosen");
    }
    items.forEach(function (item) {
      item.setAttribute("aria-selected", item.dataset.value === select.value ? "true" : "false");
    });
  }

  function setActive(item) {
    if (active) {
      active.classList.remove("is-active");
    }
    active = item;
    if (item) {
      item.classList.add("is-active");
      item.scrollIntoView({ block: "nearest" });
      search.setAttribute("aria-activedescendant", item.id);
    } else {
      search.removeAttribute("aria-activedescendant");
    }
  }

  function visibleItems() {
    return items.filter(function (item) {
      return !item.hidden;
    });
  }

  function filter(text) {
    var words = text.trim().toLowerCase();
    items.forEach(function (item) {
      item.hidden = words !== "" && item.textContent.toLowerCase().indexOf(words) === -1;
    });
    list.querySelectorAll(".picker-divider").forEach(function (divider) {
      divider.hidden = words !== "";
    });
    var shown = visibleItems();
    empty.hidden = shown.length > 0;
    setActive(shown[0] || null);
  }

  function open() {
    panel.hidden = false;
    button.setAttribute("aria-expanded", "true");
    search.value = "";
    filter("");
    var chosen = items.filter(function (item) {
      return item.dataset.value === select.value;
    })[0];
    if (chosen) {
      setActive(chosen);
    }
    if (longList) {
      search.focus();
    } else {
      list.tabIndex = -1;
      list.focus();
    }
  }

  function close(focusButton) {
    panel.hidden = true;
    button.setAttribute("aria-expanded", "false");
    if (focusButton) {
      button.focus();
    }
  }

  function choose(item) {
    select.value = item.dataset.value;
    select.dispatchEvent(new Event("change", { bubbles: true }));
    showChoice();
    close(true);
  }

  function move(step) {
    var shown = visibleItems();
    var place = shown.indexOf(active) + step;
    if (place < 0) {
      place = 0;
    }
    if (place >= shown.length) {
      place = shown.length - 1;
    }
    setActive(shown[place] || null);
  }

  function keys(event) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      move(1);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      move(-1);
    } else if (event.key === "Enter") {
      // Enter picks the country instead of sending the form.
      event.preventDefault();
      if (active) {
        choose(active);
      }
    } else if (event.key === "Escape") {
      event.preventDefault();
      close(true);
    } else if (event.key === "Tab") {
      close(false);
    }
  }

  button.addEventListener("click", function () {
    if (panel.hidden) {
      open();
    } else {
      close(true);
    }
  });
  button.addEventListener("keydown", function (event) {
    if (event.key === "ArrowDown" && panel.hidden) {
      event.preventDefault();
      open();
    }
  });
  search.addEventListener("input", function () {
    filter(search.value);
  });
  search.addEventListener("keydown", keys);
  list.addEventListener("keydown", keys);

  // A click anywhere else closes the list.
  document.addEventListener("click", function (event) {
    if (!panel.hidden && !wrapper.contains(event.target)) {
      close(false);
    }
  });

  showChoice();
}

// The name of the field, such as "Nationality", from the select's aria-label.
function labelText(select) {
  return select.getAttribute("aria-label") || "Country";
}
