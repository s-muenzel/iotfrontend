"use strict";

(function () {
  let entries = [];

  async function refresh() {
    try {
      const response = await fetch("/errors");
      if (!response.ok) return;
      const data = await response.json();
      entries = data.entries || [];
      render();
    } catch (error) {
      console.error("Fehlerverlauf konnte nicht geladen werden.", error);
    }
  }

  function render() {
    const banner = document.getElementById("fehler_meldung");
    const indicator = document.getElementById("fehler_verlauf_button");
    const newestUnacknowledged = entries.find(function (entry) {
      return !entry.acknowledged;
    });

    if (newestUnacknowledged) {
      banner.textContent = newestUnacknowledged.message;
      banner.hidden = false;
    } else {
      banner.hidden = true;
      banner.textContent = "";
    }

    indicator.hidden = entries.length === 0;
    document.getElementById("fehler_verlauf_anzahl").textContent =
      entries.length;

    const list = document.getElementById("fehler_verlauf_liste");
    list.replaceChildren();
    entries.forEach(function (entry) {
      const row = document.createElement("li");
      const time = document.createElement("time");
      time.dateTime = entry.timestamp;
      time.textContent = new Date(entry.timestamp).toLocaleString("de-DE");
      const message = document.createElement("div");
      message.textContent = entry.message;
      const actions = document.createElement("div");
      actions.className = "fehler-verlauf-actions";

      if (!entry.acknowledged) {
        const acknowledge = document.createElement("button");
        acknowledge.type = "button";
        acknowledge.className = "w3-button w3-small w3-theme w3-round";
        acknowledge.textContent = "Bestätigen";
        acknowledge.addEventListener("click", function () {
          acknowledgeEntry(entry.id);
        });
        actions.append(acknowledge);
      } else {
        const reopen = document.createElement("button");
        reopen.type = "button";
        reopen.className = "w3-button w3-small w3-light-grey w3-round";
        reopen.textContent = "Anzeigen";
        reopen.addEventListener("click", function () {
          banner.textContent = entry.message;
          banner.hidden = false;
        });
        actions.append(reopen);
      }

      const clear = document.createElement("button");
      clear.type = "button";
      clear.className = "w3-button w3-small w3-pale-red w3-text-red w3-round";
      clear.textContent = "Löschen";
      clear.addEventListener("click", function () {
        clearEntry(entry.id);
      });
      actions.append(clear);
      row.append(time, message, actions);
      list.append(row);
    });
  }

  async function acknowledgeEntry(id) {
    await fetch("/errors/" + id + "/acknowledge", { method: "POST" });
    await refresh();
  }

  async function clearEntry(id) {
    await fetch("/errors/" + id + "/clear", { method: "POST" });
    await refresh();
  }

  window.Fehlermeldung = function (message) {
    fetch("/errors", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: message })
    }).finally(refresh);
  };

  document.addEventListener("DOMContentLoaded", function () {
    document.getElementById("fehler_verlauf_button").addEventListener(
      "click",
      function () {
        document.getElementById("fehler_verlauf_dialog").showModal();
      }
    );
    document.getElementById("fehler_verlauf_schliessen").addEventListener(
      "click",
      function () {
        document.getElementById("fehler_verlauf_dialog").close();
      }
    );
    refresh();
  });

  window.setInterval(refresh, 5000);
})();
