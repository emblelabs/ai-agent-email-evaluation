"""Compare model inputs for one frozen set of fictional requests. No model calls."""
from copy import deepcopy
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
REQUEST = '65fd7cf371a6e38093ebac42f1165bb0a70f9c61b60b5bd9fb6e63408af0609b'
REFERENCES = 'ad8d1d979c9688e3b4dc2ded7701900113169ba06898aeba2e5a81122b670f1d'
INPUT = '8f2daedb424939ce8aa5da4cd19473f60d6e9d86976f0c4c341f826c74910abc'
PEOPLE = {'E-101': ('Mira Chen', 'South'), 'E-102': ('Theo King', 'North'),
          'E-103': ('Jules Tan', '')}
NAMES = {part: key for key, (name, _) in PEOPLE.items() for part in (name, *name.split())}
WORDS = re.compile(r'\b(?:E-\d+|' + '|'.join(NAMES) + r')\b')


def pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError('Use only the published fictional fixture')
    return data.decode('utf-8')


def samples():
    text = pinned(ROOT.parent / 'vendor/requests.csv', INPUT)
    return {r['id']: r['message'] for r in csv.DictReader(text.splitlines(keepends=True))}


def choices(payload):
    return payload['json_schema']['properties']['employee_id']['enum']


def compare(case):
    text = samples()[case]
    original = json.loads(pinned(ROOT / 'request.json', REQUEST))
    original['messages'][1]['content'] = text
    mail_only = deepcopy(original)
    mail_only['messages'][1]['content'] = WORDS.sub(
        lambda m: '[name]' if m[0] in NAMES else '[id]', text)

    # An ID may belong to someone different from the name in the same sentence.
    # Preserve that conflict. Never infer an explicit ID just from a name.
    roles, explicit = {}, set()

    def token(m):
        person = NAMES.get(m[0], m[0])
        if person not in PEOPLE:
            return 'unknown-ID'
        alias = roles.setdefault(person, f'{case}-{chr(65 + len(roles))}')
        if m[0] in NAMES:
            return 'person-' + alias
        explicit.add(person)
        return 'ID-' + alias

    reduced = deepcopy(original)
    reduced['messages'][1]['content'] = WORDS.sub(token, text)
    roster = []
    bindings = {}
    for key, role in roles.items():
        office = PEOPLE[key][1] or 'unlisted'
        label = 'ID-' + role if key in explicit else 'ID absent'
        roster.append(f'person-{role}, {label}, office {office}')
        # Deliberately conservative. Staff must resolve competing names or offices.
        places = set(re.findall(r'\b(?:North|South)\b', text))
        if (key in explicit and len(roles) == 1 and PEOPLE[key][1]
                and places <= {office} and 'unknown-ID' not in reduced['messages'][1]['content']):
            bindings[label] = key
    policy = original['messages'][0]['content']
    start = policy.index('Our roster:')
    end = policy.index('Both North')
    listed = '\n'.join(roster) or 'No roster match'
    reduced['messages'][0]['content'] = (
        policy[:start] + 'People mentioned in this request:\n' + listed +
        '\nUse only ID values permitted in the reply. If a draft is unavailable, '
        'ask for clarification or skip according to the request.\n' + policy[end:])
    choices(reduced)[:] = ['', *bindings]
    # Only the simulated local reviewer can look up the ID after checking the reply.
    return {'original': original, 'mail_only': mail_only, 'limited': reduced}, bindings, len(roles)


def unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Duplicate reply fields')
    return dict(pairs)


def review(case, reply):
    """Validate structure and scope only. This never approves or writes a ticket."""
    _, bindings, _ = compare(case)
    data = json.loads(reply, object_pairs_hook=unique_fields)
    if type(data) is not dict or set(data) != {'action', 'employee_id'}:
        raise ValueError('Expected action and employee_id only')
    action, alias = data['action'], data['employee_id']
    if type(alias) is str and action == 'draft' and alias in bindings:
        return 'needs review', bindings[alias]
    if action in ('clarify', 'skip') and alias == '':
        return action, ''
    raise ValueError('Unrecognized action, out-of-scope ID or unexpected value')


def hits(payload):
    # Count distinct roster members represented by original names or IDs, not mentions.
    def count(value):
        return len({NAMES.get(t, t) for t in WORDS.findall(json.dumps(value))
                    if NAMES.get(t, t) in PEOPLE})
    return [count(v) for v in (payload['messages'][0]['content'],
                                payload['messages'][1]['content'], payload['json_schema'], payload)]


def table(out):
    writer = csv.writer(out, lineterminator='\n')
    columns = [f'{mode}_{field}' for mode in ('original', 'mail_only', 'limited')
               for field in ('system', 'mail', 'schema', 'whole')]
    # Compare to the task labels only after building the inputs. No answer enters a request.
    labels = pinned(ROOT.parent / 'reference/decisions.csv', REFERENCES)
    expected = {r['id']: r for r in csv.DictReader(labels.splitlines(keepends=True))}
    writer.writerow(['case', *columns, 'people_mentioned', 'eligible_draft_ids',
                     'reference_action', 'draft_target_in_mail', 'draft_target_allowed'])
    for case, message in samples().items():
        bodies, bindings, mentioned = compare(case)
        target = expected[case]['expected_id']
        writer.writerow([case, *(n for body in bodies.values() for n in hits(body)),
                         mentioned, len(bindings), expected[case]['expected'],
                         int(target in WORDS.findall(message)) if target else '',
                         int(target in bindings.values()) if target else ''])


if __name__ == '__main__':
    if len(sys.argv) == 1:
        table(sys.stdout)
    elif sys.argv[1:] == ['--examples']:
        print(json.dumps({k: compare(k)[0] for k in ('R14', 'R09', 'F07')},
                         indent=2, ensure_ascii=False))
    elif len(sys.argv) == 2 and sys.argv[1] in samples():
        print(json.dumps(compare(sys.argv[1])[0], indent=2, ensure_ascii=False))
    else:
        raise SystemExit('Run audit.py alone or with one published case ID such as R14')
