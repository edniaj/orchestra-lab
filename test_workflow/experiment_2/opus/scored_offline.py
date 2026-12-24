"""Check that each scored release already includes its reviewed evidence."""
import cases
import controls
from scored_addenda import NOTES


def stage():
    missions = tuple(m for m in cases.MISSIONS if m.startswith('M'))
    if set(missions) != set(NOTES):
        raise ValueError('Reviewed releases have changed')
    for mission in missions:
        files = cases.view(cases.get(mission), 4)
        for path, paragraph in NOTES[mission].items():
            text = files.get(path, '')
            if text.count(paragraph) != 1 or not text.endswith('\n\n' + paragraph + '\n'):
                raise ValueError(f'Expected one reviewed note in {mission} {path}')
    return missions


if __name__=='__main__':
    missions=stage()
    controls.validate(missions,cases.HERE/'audit',3)
