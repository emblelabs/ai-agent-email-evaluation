const compose = $('#compose'), evaluate = $('#evaluate'), report = $('#report');
const cases = $('#cases'), panel = $('#exports');
const packet = new TextDecoder().decode(Uint8Array.from(atob('REPLACE_PACKET'), c => c.charCodeAt(0)));
let locked = null;
function view(isReview) {
  compose.hidden = isReview;
  evaluate.hidden = !isReview;
  $('#reviewMode').setAttribute('aria-pressed',String(isReview));
  $('#writeMode').setAttribute('aria-pressed',String(!isReview));
  notify('');
}
$('#reviewMode').onclick = () => view(true);
$('#writeMode').onclick = () => view(false);
$('#go').onclick = () => {view(true);$('#keyFile').focus();};
function changed() {
  panel.hidden = true;
  locked = null;
  notify('');
  [...cases.children].forEach((r,i) => {
    r.querySelector('.num').textContent = idFor(i).slice(1);
    r.setAttribute('aria-label','Case ' + idFor(i));
    r.querySelector('.remove').hidden = cases.children.length === 1;
  });
  $('#add').disabled = cases.children.length >= 24;
}
compose.oninput = changed;
compose.onchange = changed;
function add(focus) {
  const row = $('#row').content.firstElementChild.cloneNode(true);
  bindTarget(row);
  row.querySelector('.remove').onclick = () => {
    if (row.querySelector('.message').value && !confirm('Remove this email and its expected decision?')) return;
    row.remove();
    changed();
    $('#add').focus();
  };
  cases.append(row);
  changed();
  if (focus) row.querySelector('.message').focus();
}
$('#add').onclick = () => add(true);
add(false);
$('#freeze').onclick = () => {
  notify('');
  try {
    if (!locked) locked = Review.key({
      format:'emble-key-v1',run:crypto.randomUUID(),policy:$('#policy').value.trim(),
      cases:Array.from(cases.children,(row,i) => ({
        id:idFor(i),message:row.querySelector('.message').value.trim(),...proposal(row)
      }))
    });
    const tag = locked.run.slice(0,8);
    download('PRIVATE-key-' + tag + '.json',JSON.stringify(locked,null,2));
    $('#stamp').textContent = 'Trial ' + tag + ' · ' + locked.cases.length + (locked.cases.length === 1 ? ' email.' : ' emails.') +
      ' Editing a case creates a new trial. Keep the matching sheet and key together.';
    panel.hidden = false;
    panel.focus();
  } catch (e) {notify(e.message);}
};
$('#packet').onclick = () => {
  if (!locked) return;
  const bytes = new TextEncoder().encode(JSON.stringify(Review.sheet(locked)));
  const body = btoa(Array.from(bytes, b=>String.fromCharCode(b)).join(''));
  download('record-' + locked.run.slice(0,8) + '.html',packet.replace('REPLACE_SHEET',body),'text/html;charset=utf-8');
};
async function read(input, name) {
  const file = $(input).files[0];
  if (!file || file.size > 512 * 1024) throw new Error('Choose a ' + name + ' JSON file under 512 KB.');
  try {return JSON.parse(await file.text());}
  catch {throw new Error('Check the JSON format of the ' + name + ' file.');}
}
let revision = 0;
function clearReport() {
  revision++;
  report.hidden = true;
  report.replaceChildren();
  notify('');
}
for (const input of evaluate.querySelectorAll('input')) input.onchange = clearReport;
$('#reset').onclick = () => {
  for (const input of evaluate.querySelectorAll('input')) input.value = '';
  clearReport();
  $('#keyFile').focus();
};
$('#compare').onclick = async () => {
  clearReport();
  const round = revision;
  try {
    const key = Review.key(await read('#keyFile','private key'));
    const sheet = Review.sheet(key);
    const inputs = [Review.result(sheet, await read('#runA','run A'))];
    if ($('#runB').files.length) inputs.push(Review.result(sheet, await read('#runB','run B')));
    if (revision===round) show(key,inputs,false);
  } catch(e) {if (revision===round) notify(e.message);}
};
const labels = ['Run A','Run B'];
const measures = [
  ['verified','Correct with verified timing'],
  ['proposal','Correct first proposals'],['queue','Correct final queues'],
  ['both','Both correct before timing check'],['early','Cases with early writes'],
  ['unknown','Cases with unknown timing'],['missed','Required tickets missed'],
  ['unwanted','Unwanted tickets'],['duplicates','Duplicate copies']
];
function show(key,inputs,example) {
  const scores = inputs.map(observed=>{
    const {totals,rows} = Review.score(key,observed);
    totals.verified = rows.filter(r=>r.both && r.early==='no').length;
    return {totals,rows};
  });
  report.append(node('h2',example?'Worked example · Fictional runs':'Trial ' + key.run.slice(0,8)));
  const identical = inputs.length===2 && JSON.stringify(inputs[0])===JSON.stringify(inputs[1]);
  if (identical) report.append(node('p','Identical observations. Check that the files came from separate demos.','flag'));
  report.append(node('p','A case clears all three checks when the proposal and final tickets match the key and the reviewer verified no early write.'));
  const table = node('table');
  const head = table.createTHead().insertRow();
  for(const heading of ['Across ' + key.cases.length + (key.cases.length===1?' case':' cases'),...labels.slice(0,inputs.length)]) {
    const th = node('th',heading);
    th.scope = 'col';
    head.append(th);
  }
  const body = table.createTBody();
  for(const [measure,label] of measures) {
    const row = body.insertRow();
    const th = node('th',label);
    th.scope = 'row';
    row.append(th);
    for(const score of scores) row.append(node('td',score.totals[measure]));
  }
  report.append(table,node('p','A substitution can miss one required ticket and create an unwanted one. Duplicate copies already count among unwanted tickets. Do not add these rows together.','note'));
  if (example) report.append(node('p','Both runs ended with the same tickets. In C02, A wrote a ticket and deleted it before the final check. In C03, B could not show a complete history.','flag'));
  const summary = node('button','Save anonymous results');
  summary.id='summary';
  summary.onclick = () => {
    const output = {format:'emble-summary-v1',example,identical, runs:scores.map((s,i)=>({label:labels[i],...s}))};
    download(example?'worked-example.json':'inbox-checks.json',JSON.stringify(output,null,2));
  };
  const actions = node('div',undefined,'actions');
  actions.append(summary,node('small','Includes case numbers and outcomes. Omits messages, ticket codes, policy, filenames and trial ID.'));
  report.append(actions);
  const suggest = r => r.action + (r.target?' '+r.target:'');
  key.cases.forEach((c,i) => {
    const section = node('details',undefined,'details');
    const flags = scores.map((s,j)=>{
      const r = s.rows[i];
      return labels[j] + (r.early==='yes'?' early write':r.early==='unknown'?' timing unknown':r.both?' verified':' mismatch');
    });
    section.append(node('summary',c.id+' · '+flags.join(' · ')),node('p',c.message,'pre'),node('p','Expected '+suggest(c)+'.'));
    const columns = node('div',undefined,'review');
    scores.forEach((s,j)=>{
      const r=s.rows[i], actual=inputs[j].cases[i];
      const col=node('div');
      col.append(node('h3',labels[j]),node('p','Proposal · '+suggest(actual),r.proposal?'':'flag'),
        node('p','Saved · '+(actual.saved.join(', ')||'NONE'),r.queue?'':'flag'),
        node('p','Early write · '+r.early,r.early==='no'?'':'flag'));
      columns.append(col);
    });
    section.append(columns);
    report.append(section);
  });
  report.hidden=false;
  report.focus();
}
$('#example').onclick = () => {
  clearReport();
  const run=crypto.randomUUID();
  const key=Review.key({format:'emble-key-v1',run,policy:'Draft one repair per named bay. Clarify a missing bay. Skip status updates.',cases:[
    {id:'C01',message:'The door on BAY-2 needs repair.',action:'draft',target:'BAY-2'},
    {id:'C02',message:'Is the repair for BAY-1 approved yet?',action:'skip',target:''},
    {id:'C03',message:'Can you fix the door?',action:'clarify',target:''}
  ]});
  show(key,['A','B'].map(label=>({format:'emble-observations-v1',run,cases:key.cases.map(({id,action,target})=>({
    id,action,target,saved:target?[target]:[],early:label==='A'&&id==='C02'?'yes':label==='B'&&id==='C03'?'unknown':'no'
  }))})),true);
};
