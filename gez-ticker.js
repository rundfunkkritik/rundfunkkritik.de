/* GEZ-Ticker: gleichmäßige Hochrechnung der Beitragserträge.
   Basis: 8,72 Mrd. Euro (Jahresbericht 2025 des Beitragsservice).
   Neuer Jahresbericht: nur JAHRESERTRAG hier und die Texte im Ticker (index.html) anpassen. */
(function () {
  var JAHRESERTRAG = 8720000000;
  var START = Date.UTC(2026, 11, 31, 23, 0, 0); // 1.1.2027, 0:00 Uhr deutscher Zeit
  var JE_SEKUNDE = JAHRESERTRAG / (365 * 24 * 60 * 60);

  var seit = document.getElementById('gez-seit-oeffnen');
  var gesamt = document.getElementById('gez-seit-2027');
  var hinweis = document.getElementById('gez-countdown');
  if (!seit || !gesamt || !hinweis) return;

  var geoeffnet = Date.now();
  var euro = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' });

  function zwei(n) { return (n < 10 ? '0' : '') + n; }

  function zeige() {
    var jetzt = Date.now();
    seit.textContent = euro.format(Math.max(0, jetzt - geoeffnet) / 1000 * JE_SEKUNDE);
    gesamt.textContent = euro.format(Math.max(0, jetzt - START) / 1000 * JE_SEKUNDE);
    if (jetzt < START) {
      var rest = Math.ceil((START - jetzt) / 1000);
      var tage = Math.floor(rest / 86400);
      hinweis.textContent = 'Startet in ' + (tage ? tage + (tage === 1 ? ' Tag ' : ' Tagen ') : '') +
        zwei(Math.floor(rest % 86400 / 3600)) + ':' + zwei(Math.floor(rest % 3600 / 60)) + ':' + zwei(rest % 60);
    } else {
      hinweis.textContent = '';
    }
  }

  zeige();
  setInterval(zeige, 100);
})();
