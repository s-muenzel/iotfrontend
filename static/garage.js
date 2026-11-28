var garageCommandTimeout;
var garagePendingCommand = null;
var garageReportedStatus = {
	className: "garage-status is-unknown",
	text: "Unbekannt"
};

function Garage_RestoreCommandFeedback() {
	window.clearTimeout(garageCommandTimeout);
	garageCommandTimeout = null;
	garagePendingCommand = null;
	document.getElementById("garage_status").className =
		garageReportedStatus.className;
	document.getElementById("garage_status").textContent =
		garageReportedStatus.text;
	["B_Auf", "B_Zu"].forEach(function (id) {
		var button = document.getElementById(id);
		button.classList.remove("is-command-sent");
		button.querySelector("span").textContent =
			id === "B_Auf" ? "Öffnen" : "Schliessen";
	});
}

function Garage_Img(wert) {
	var visual = document.getElementById("garage_tor");
	var status = document.getElementById("garage_status");
	if (wert == 0) {
		visual.className = "garage-visual garage-open";
		visual.setAttribute("aria-label", "Garagentor geöffnet");
		garageReportedStatus = {
			className: "garage-status is-open",
			text: "Geöffnet"
		};
	} else if (wert == 1) {
		visual.className = "garage-visual garage-closed";
		visual.setAttribute("aria-label", "Garagentor geschlossen");
		garageReportedStatus = {
			className: "garage-status is-closed",
			text: "Geschlossen"
		};
	} else {
		visual.className = "garage-visual garage-unknown";
		visual.setAttribute("aria-label", "Garagentorstatus unbekannt");
		garageReportedStatus = {
			className: "garage-status is-unknown",
			text: "Unbekannt"
		};
	}

	var commandReachedTarget = garagePendingCommand === "Auf" && wert == 0
		|| garagePendingCommand === "Zu" && wert == 1;
	if (garagePendingCommand && commandReachedTarget) {
		Garage_RestoreCommandFeedback();
	} else if (!garagePendingCommand) {
		status.className = garageReportedStatus.className;
		status.textContent = garageReportedStatus.text;
	}
}

function fahre_Garagentor(wert) {
	var xhttp = new XMLHttpRequest();
	xhttp.onreadystatechange = function () { };
	xhttp.open("GET", "http://192.168.2.97/" + wert, true);
	xhttp.send();

	Garage_RestoreCommandFeedback();
	garagePendingCommand = wert;
	var commandLabel = wert === "Auf" ? "Öffnen" : "Schliessen";
	var button = document.getElementById(wert === "Auf" ? "B_Auf" : "B_Zu");
	button.classList.add("is-command-sent");
	button.querySelector("span").textContent = "Gesendet";
	var status = document.getElementById("garage_status");
	status.className = "garage-status is-command-sent";
	status.textContent = commandLabel + " gesendet";
	garageCommandTimeout = window.setTimeout(
		Garage_RestoreCommandFeedback, 10000
	);
}

function Werte_Init_Garage() {
	var xhttp_garage = new XMLHttpRequest();
	xhttp_garage.onreadystatechange = function () {
		if (this.readyState == 4 && this.status == 200) {
			var obj = JSON.parse(this.responseText);
			Garage_Img(obj.garage_tor);
		}
	}
	xhttp_garage.open("GET", "status_g", true);
	xhttp_garage.send();
}
