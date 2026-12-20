"""Offline editorial examples and shared import contract."""

TEXT = 'title explanation audience language concept hook narration editing caption cta'.split()
SCENE = {'start', 'end', 'visual', 'prompt'}
FIELDS = set(TEXT) | {'id', 'duration', 'angles', 'hashtags', 'storyboard'}


def validate(b, key):
    def check(ok, name):
        if not ok:
            raise ValueError('Invalid brief: ' + name)

    def string(v):
        return isinstance(v, str) and bool(v.strip())

    check(isinstance(b, dict) and set(b) == FIELDS, 'fields')
    check(b['id'] == key, 'id')
    for k in TEXT:
        check(string(b[k]), k)
    check(type(b['duration']) is int and 10 <= b['duration'] <= 180, 'duration')
    for k in ['angles', 'hashtags']:
        a = b[k]
        check(isinstance(a, list) and a and all(map(string, a)), k)
    check(len(b['angles']) == len(set(b['angles'])) == 3, 'three unique angles')
    check(all(h.startswith('#') and len(h)>1 and not any(c.isspace() for c in h)
              for h in b['hashtags']), 'hashtags')
    scenes = b['storyboard']
    check(isinstance(scenes, list) and len(scenes) >= 2, 'storyboard')
    t = 0
    for s in scenes:
        check(isinstance(s, dict) and set(s) == SCENE, 'scene fields')
        check(type(s['start']) is type(s['end']) is int and s['start']==t<s['end'], 'timing')
        check(string(s['visual']) and string(s['prompt']), 'scene content')
        t = s['end']
    check(t == b['duration'], 'final timestamp')
    return b


def example(d):
    topic = d['title']
    tea = d['id']=='demo-MA-tea'
    if tea:
        title = 'Can you recognize Morocco by sound?'
        hook = 'Close your eyes. What’s being made in this kitchen?'
        lines = ['First, a handful of mint brushes the rim of a glass.',
                 'Then a silver lid clicks shut. Listen for the last clue, a long pour and a little fizz.',
                 'It’s Moroccan mint tea. In our house, that sound means someone just pulled up another chair.']
        shots = ['Extreme close-up of a glass rim in shadow', 'Fingers separating fresh mint leaves',
                 'Silver teapot lid closing, cut to bubbles forming', 'Wide reveal of a Moroccan tea tray and an extra chair']
        angles = ['Guess the ingredient in three sounds', 'Interview a grandparent about serving guests',
                  'Compare two family tea trays in split screen']
        cta = 'What sound means home to you?'
    else:
        title = 'A second look at ' + topic
        hook = 'What did you notice first about ' + topic + '?'
        lines = ['I put the same question to two friends and gave them five seconds to sketch their answer.',
                 'Now put the drawings side by side. Look at the shapes they kept and what they left out.',
                 'That difference is the story. Even with the same starting point, we can see completely different things.']
        shots = ['Handwritten topic card reading '+topic, 'Two blank sketchbooks and a timer',
                 'Overhead comparison of two original sketches about '+topic, 'Circle a contrasting detail with a pencil']
        angles = ['Ask a beginner to explain '+topic, 'Film a silent sketch challenge', 'Compare first impressions across generations']
        cta = 'What would you draw?'
    b = dict(id=d['id'], title=title, explanation=(
        f"{topic} gained {d['jump']} places in {d['region']}. Views changed by {d['growth_pct']}% "
        f"and engagement reached {d['engagement_pct']}%. Score {d['score']}/100."),
        audience='Young Moroccans and diaspora who enjoy food stories' if tea else 'Curious short-form viewers following '+topic,
        language='English', duration=30, concept='Reveal mint tea through sound before showing the tray.' if tea else 'Stage a two-person drawing experiment about '+topic,
        angles=angles, hook=hook, narration=' '.join([hook, *lines, cta]),
        storyboard=[dict(start=a,end=z,visual=v,prompt='Vertical 9:16 documentary still, warm window light, natural textures, no logos. '+v)
                    for a,z,v in zip([0,4,11,21],[4,11,21,30],shots)],
        editing='Cut on each sound. Keep the tray hidden until second 21. Duck music under the pour.' if tea else 'Use a countdown overlay and split screen. Hold the comparison for three seconds.',
        caption=title+' '+cta, hashtags=['#Morocco','#MintTea','#SoundQuiz'] if tea else ['#FirstImpressions','#SketchChallenge'], cta=cta)
    return validate(b,d['id'])


def markdown(b):
    rows = ['# '+b['title'], f"{b['language']} | {b['duration']} seconds"]
    for k in ['explanation','audience','concept','angles','hook','narration','storyboard','editing','caption','hashtags','cta']:
        v = b[k]
        if k=='storyboard':
            v = '\n\n'.join(f"**{s['start']}–{s['end']}s** {s['visual']}  \nPrompt — {s['prompt']}" for s in v)
        elif isinstance(v,list):
            v = '\n'.join('- '+x for x in v)
        rows.extend(['## '+k.capitalize(), v])
    return '\n\n'.join(rows)
