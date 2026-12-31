/* "Bild teilen": nur anzeigen, wenn das Gerät Dateien teilen kann (meist Handy). */
(function () {
  if (!navigator.canShare || !navigator.canShare({ files: [new File([''], 'a.png', { type: 'image/png' })] })) return;
  document.querySelectorAll('button[data-bild]').forEach(function (knopf) {
    knopf.hidden = false;
    knopf.addEventListener('click', function () {
      fetch(knopf.dataset.bild).then(function (r) { return r.blob(); }).then(function (blob) {
        return navigator.share({ files: [new File([blob], 'rundfunkkritik.png', { type: 'image/png' })], text: knopf.dataset.text });
      }).catch(function () {});
    });
  });
})();
