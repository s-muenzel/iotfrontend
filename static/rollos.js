function Rollo_Hoch(zimmer_url, zimmer) {
	if (zimmer) {
		document.getElementById("rollo_" + zimmer + "_wert").value = 100;
		Rollo_Img(zimmer);
	}
	fahre_Rollo(zimmer_url, 100);
}

function Rollo_Runter(zimmer_url, zimmer) {
	if (zimmer) {
		document.getElementById("rollo_" + zimmer + "_wert").value = 0;
		Rollo_Img(zimmer);
	}
	fahre_Rollo(zimmer_url, 0);
}

function Rollo_Wert(zimmer, zimmer_url) {
	var wert = document.getElementById("rollo_" + zimmer + "_wert").value;
	fahre_Rollo(zimmer_url, wert);
	Rollo_Img(zimmer); // auf aktive RÃƒÆ’Ã‚Â¼ckmeldung warten...
}

function fahre_Rollo(rollo_url, pos) {
	var xhttp = new XMLHttpRequest();
	xhttp.onreadystatechange = function () { };
	xhttp.open("GET", rollo_url + 'roller/0?go=to_pos&roller_pos=' + pos, true);
	xhttp.send();
}

function Rollo_Img(zimmer) {
	var input = document.getElementById("rollo_" + zimmer + "_wert");
	var visual = document.getElementById("rollo_" + zimmer);
	var status = document.getElementById("rollo_" + zimmer + "_status");
	var wert = Number(input.value);
	if (!Number.isFinite(wert)) wert = 30;
	wert = Math.max(0, Math.min(100, wert));
	input.value = wert;
	visual.style.setProperty("--opening", wert + "%");
	visual.style.setProperty("--blind-height", (100 - wert) * 0.92 + "%");
	visual.setAttribute("aria-label", visual.getAttribute("aria-label").replace(/, .*$/, "") + ", " + wert + " Prozent geÃƒÂ¶ffnet");
	if (status) status.textContent = wert + " %";
}

function Werte_Init_Rollo() {
	var xhttp_rollo = new XMLHttpRequest();
	xhttp_rollo.onreadystatechange = function () {
		if (this.readyState == 4 && this.status == 200) {
			var obj = JSON.parse(this.responseText);
			document.getElementById("rollo_tim_wert").value = obj.rollo_tim;
			Rollo_Img("tim");
			document.getElementById("rollo_eva_wert").value = obj.rollo_eva;
			Rollo_Img("eva");
			document.getElementById("rollo_sz_wert").value = obj.rollo_sz;
			Rollo_Img("sz");
			document.getElementById("rollo_bad_wert").value = obj.rollo_bad;
			Rollo_Img("bad");
		}
	}
	xhttp_rollo.open("GET", "status_r", true);
	xhttp_rollo.send();
}
