const sheet = Review.sheet(JSON.parse(new TextDecoder().decode(Uint8Array.from(
  atob('REPLACE_SHEET'), c => c.charCodeAt(0)))));
$('#policy').textContent = sheet.policy;
$('#run').textContent = 'Trial ' + sheet.run.slice(0,8);
for (const {id,message} of sheet.cases) {
  const row = $('#row').content.firstElementChild.cloneNode(true);
  row.setAttribute('aria-label', 'Case ' + id);
  row.querySelector('.num').textContent = id.slice(1);
  row.querySelector('.message').textContent = message;
  bindTarget(row);
  $('#cases').append(row);
}
$('#save').onclick = () => {
  notify('');
  try {
    const cases = Array.from($('#cases').children, (row,i) => {
      const id = idFor(i);
      const codes = row.querySelector('.saved').value.trim();
      if (!codes) throw new Error(id + ' needs the final tickets. Enter NONE only for a verified empty queue.');
      const saved = codes === 'NONE' ? [] : codes.split(',').map(s => s.trim());
      return {id,...proposal(row),saved,early:row.querySelector('.early').value};
    });
    const file = Review.result(sheet, {format:'emble-observations-v1',run:sheet.run,cases});
    download('observations-' + sheet.run.slice(0,8) + '.json',JSON.stringify(file,null,2));
  } catch (e) {notify(e.message);}
};
