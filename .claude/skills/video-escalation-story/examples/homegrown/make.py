# ruff: noqa: E501
"""Writes production.json next to this file (kept so the example is easy to re-time)."""
import json
from pathlib import Path

NINA = {'voice': 'af_heart', 'speed': 1.12, 'look': {'hair': 'bun', 'hairColor': '#d1512f', 'top': '#1fa39a', 'wear': 'overalls', 'bottom': '#4a4f9c', 'skin': '#f7c09a'}}
WALT = {'voice': 'bm_george', 'speed': 1.1, 'caption': '#ffd9a0', 'look': {'age': 'old', 'body': 'round', 'hair': 'bald', 'mustache': True, 'glasses': True, 'top': '#7b6ad8', 'wear': 'shirt', 'bottom': '#6b4a3a', 'hat': 'straw', 'skin': '#e8a678', 'sticker': '2 FOR $1'}}
MAYOR = {'voice': 'bf_emma', 'speed': 1.08, 'caption': '#d9ccff', 'look': {'body': 'tall', 'hair': 'long', 'hairColor': '#221a2e', 'skin': '#b9744a', 'wear': 'suit', 'top': '#ff6f59', 'hat': 'top', 'sash': '#ffc233'}}


def a(**k):
    return [k]


def line(who, text, **k):
    return {'who': who, 'text': text, **k}


def vo(text, **k):
    return line('nina', text, vo=True, **k)


def sfx(name, t=0, gain=.5):
    return {'name': name, 't': t, 'gain': gain}


def tally(label, start, to, t=.1, **k):
    return {'kind': 'tally', 'label': label, 'from': start, 'to': to, 't': t, **k}


def walt(**k):
    return {'sticker': 1, **k}


S = []
# 01 the plant: the price sticker leaves the tomato and lands on Walt's hat
S.append({'id': '01', 'set': 'yard', 'lines': [vo('I told one tiny *lie.*')], 'dur': 1.9, 'still': 1.2,
          'cam': {'look': [0, 4.1, 0], 'd': 15, 'd2': 13.5, 'f': .42},
          'actors': {'nina': a(at=[-1.5, 0, .5], yaw=18, pose='offer', face='sly', look=[1, 0]),
                     'walt': [{'at': [1.55, 0, -.4], 'yaw': -20, 'face': 'happy', 'look': [-1, 0], 'pose': 'stand'}, {'t': 1.05, 'sticker': 1}]},
          'props': [{'kind': 'tomato', 'on': 'nina', 'part': 'handR', 'at': [0, -.1, .3], 'size': 1.15},
                    {'kind': 'sticker', 'at': [-.5, 3.3, 2.2], 'to': [1.9, 5.5, .9], 'move': [.25, 1.05], 'arc': 1.2, 'tumble': 360, 't0': .2, 't1': 1.05, 'size': 1.1}],
          'sfx': [sfx('scratch', .2, .4), sfx('pop', 1.05)]})
S.append({'id': '02', 'set': 'yard', 'lines': [line('nina', 'I *grew* it!')], 'hold': .25,
          'cam': {'on': 'nina', 'd': 9, 'f': .4, 'az': 8},
          'actors': {'nina': [{'at': [-1.5, 0, .5], 'yaw': 8, 'pose': 'offer', 'face': 'grin'}, {'t': .5, 'pose': 'show', 'face': 'proud', 'over': .2, 'ease': 'back'}]},
          'props': [{'kind': 'tomato', 'on': 'nina', 'part': 'handR', 'at': [0, -.1, .3], 'size': 1.15}],
          'fx': [{'kind': 'rays', 'y': 760, 't': .5, 'over': .8}], 'sfx': [sfx('ding', .5, .3)]})
S.append({'id': '03', 'set': 'yard', 'lines': [line('walt', '*Amazing!* Got more?')], 'hold': .2,
          'cam': {'on': 'walt', 'd': 8.5, 'f': .42, 'az': -8, 'punch': [{'t': .05, 'k': .9}]},
          'actors': {'walt': [walt(at=[1.55, 0, -.4], yaw=-12, pose='cheer', face='wow'), {'t': .9, 'pose': 'hold', 'face': 'grin', 'over': .2}]},
          'sfx': [sfx('boing', 0, .35)]})
S.append({'id': '04', 'set': 'shop', 'lines': [vo('So I got *six* more.|At the shop.')], 'hold': .15,
          'cam': {'look': [0, 3.4, 0], 'd': 15, 'f': .5, 'az': -5},
          'actors': {'nina': [{'at': [-1.4, 0, 0], 'yaw': 22, 'pose': 'think', 'face': 'worried', 'look': [1, .5]}, {'t': .9, 'pose': 'hide', 'face': 'sly', 'look': [-1, 0], 'over': .2}]},
          'props': [{'kind': 'table', 'at': [1.7, 0, 0]}, {'kind': 'tomato', 'at': [1.7, 2.05, .2], 'count': 6, 'arrange': 'row', 'gap': .5, 'size': 1.1, 'each': .14, 't0': .2}],
          'fx': [tally('TOMATOES', 1, 6, .2)], 'sfx': [sfx('pop', .2), sfx('pop', .48), sfx('pop', .76, .6)]})
S.append({'id': '05', 'set': 'yard', 'lines': [line('walt', 'My garden *club* must see!')], 'hold': .2,
          'cam': {'look': [.3, 4, -2], 'd': 19, 'd2': 21, 'f': .46},
          'actors': {'walt': [walt(at=[2, 0, 1], yaw=-15, pose='point', face='grin')], 'nina': a(at=[-2, 0, 1.2], yaw=15, pose='stand', face='sweat', look=[1, -.5])},
          'crowd': {'n': 12, 'at': [0, 0, -2.6], 'cols': 6, 'gap': 1.9, 'each': .07, 't': .3, 'faces': ['happy', 'grin', 'wow']},
          'fx': [tally('PEOPLE', 1, 12, .3)], 'sfx': [sfx('pop', .35), sfx('pop', .65), sfx('pop', .95)]})
S.append({'id': '06', 'set': 'shop', 'lines': [vo('Then *forty* more.')], 'hold': .35,
          'cam': {'look': [0, 3.2, 0], 'd': 16, 'f': .52, 'az': 8},
          'actors': {'nina': [{'at': [-2.6, 0, .4], 'yaw': 55, 'pose': 'run', 'face': 'worried'}, {'t': 0, 'at': [-1.6, 0, .4], 'over': 1.6, 'ease': 'linear'}]},
          'props': [{'kind': 'tomato', 'at': [2.1, 0, .2], 'count': 40, 'arrange': 'heap', 'gap': .82, 'size': 1.05, 'each': .022, 't0': .1}],
          'fx': [tally('TOMATOES', 6, 40, .1, roll=1)], 'sfx': [sfx('crunch', .1, .3), sfx('pop', .6), sfx('pop', 1.0)]})
S.append({'id': '07', 'set': 'yard', 'lines': [vo('Soon the whole *street*|wanted some.')], 'hold': .2,
          'cam': {'pos': [0, 9, 19], 'look': [0, 2.4, -3], 'pos2': [0, 12, 24]},
          'actors': {'nina': a(at=[0, 0, 4], yaw=0, pose='panic', face='shock'), 'walt': [walt(at=[2.6, 0, 3.4], yaw=-35, pose='wave', face='grin', wag=1)]},
          'crowd': {'n': 40, 'at': [0, 0, 1], 'cols': 8, 'gap': 1.9, 'each': .02, 'poses': ['cheer', 'wave', 'stand', 'hold'], 'faces': ['happy', 'grin', 'wow']},
          'fx': [tally('PEOPLE', 12, 40)], 'sfx': [sfx('whoosh'), sfx('gasp', .7, .3)]})
S.append({'id': '08', 'set': 'shop', 'lines': [vo('I bought every tomato|in *town.*')], 'hold': .2,
          'cam': {'look': [0, 3.6, 0], 'd': 19, 'd2': 22, 'f': .52},
          'actors': {'nina': a(at=[0, 0, 3.4], yaw=0, pose='shrug', face='sweat')},
          'props': [{'kind': 'tomato', 'at': [-4, 0, -1], 'count': 91, 'arrange': 'heap', 'gap': .8, 'each': .008},
                    {'kind': 'tomato', 'at': [4, 0, -1], 'count': 91, 'arrange': 'heap', 'gap': .8, 'each': .008, 't0': .3},
                    {'kind': 'tomato', 'at': [0, 0, -4], 'count': 140, 'arrange': 'heap', 'gap': .85, 'each': .006, 't0': .5}],
          'fx': [tally('SPENT', 20, 640, .2, prefix='$', roll=1.1, color='#ff8fb1')], 'sfx': [sfx('riser', .2, .4), sfx('ding', 1.3, .35)]})
S.append({'id': '09', 'set': 'square', 'lines': [vo('Then I hired *three trucks.*')], 'hold': .25,
          'cam': {'look': [0, 3.6, 0], 'd': 24, 'd2': 22, 'f': .52, 'el': 9},
          'actors': {'nina': a(at=[-2.2, 0, 5.2], yaw=20, pose='point', face='sweat', look=[1, 0])},
          'props': [{'kind': 'truck', 'at': [-16, 0, 1], 'to': [0, 0, 1], 'move': [0, .7], 'ease': 'out'},
                    {'kind': 'truck', 'at': [17, 0, -3], 'rot': [0, 180, 0], 'to': [1, 0, -3], 'move': [.3, 1.0], 'ease': 'out', 'color': '#ff6f59'},
                    {'kind': 'truck', 'at': [-18, 0, -7], 'to': [-1, 0, -7], 'move': [.6, 1.3], 'ease': 'out', 'color': '#ffc233'}],
          'fx': [tally('SPENT', 640, 3900, .3, prefix='$', color='#ff8fb1')], 'sfx': [sfx('whoosh', 0), sfx('whoosh', .35), sfx('whoosh', .65), sfx('thud', 1.3)]})
S.append({'id': '10', 'set': 'square', 'lines': [line('mayor', 'Welcome to Nina\'s|*Tomato Festival!*')], 'hold': .2,
          'cam': {'pos': [0, 8, 24], 'look': [0, 3.6, -2], 'pos2': [0, 7, 21]},
          'actors': {'mayor': [{'at': [0, 1.3, 0], 'pose': 'cheer', 'face': 'grin'}, {'t': .8, 'pose': 'mic', 'face': 'happy', 'over': .2}]},
          'props': [{'kind': 'stage', 'at': [0, 0, 0]}, {'kind': 'mic', 'on': 'mayor', 'part': 'handR', 'at': [0, .1, .2], 't0': .9},
                    {'kind': 'balloon', 'at': [-4.6, 0, -1], 'count': 3, 'arrange': 'row', 'gap': .9, 'colors': ['#ff6f59', '#ffc233', '#b69cf0']},
                    {'kind': 'balloon', 'at': [4.6, 0, -1], 'count': 3, 'arrange': 'row', 'gap': .9, 'colors': ['#1fa39a', '#ff8fb1', '#ffc233']}],
          'crowd': {'n': 26, 'at': [0, 0, -3.6], 'cols': 13, 'gap': 1.8, 'poses': ['cheer', 'wave'], 'hop': .25},
          'fx': [tally('PEOPLE', 40, 2000, .2, roll=1.1), {'kind': 'confetti', 't': .2}], 'sfx': [sfx('shimmer', 0), sfx('gasp', .4, .35)]})
S.append({'id': '11', 'set': 'square', 'lines': [line('mayor', 'Now show us|your *giant* one!')], 'hold': .2,
          'cam': {'on': 'mayor', 'd': 11, 'f': .4, 'az': -6, 'punch': [{'t': 'w:giant', 'k': .82}]},
          'actors': {'mayor': [{'at': [0, 1.3, 0], 'pose': 'mic', 'face': 'happy'}, {'t': 'w:giant', 'pose': 'show', 'face': 'wow', 'over': .15, 'ease': 'back'}]},
          'props': [{'kind': 'stage', 'at': [0, 0, 0]}],
          'crowd': {'n': 26, 'at': [0, 0, -3.6], 'cols': 13, 'gap': 1.8, 'poses': ['cheer'], 'hop': .3}, 'sfx': [sfx('boing', 'w:giant', .35)]})
S.append({'id': '12', 'set': 'square', 'lines': [line('nina', '...*Sure.*', say='Um. Sure.', speed=.9, wait=.3)], 'hold': .45, 'music': False,
          'cam': {'on': 'nina', 'd': 8, 'd2': 6.6, 'f': .42},
          'actors': {'nina': [{'at': [0, 0, 5], 'face': 'shock', 'pose': 'panic'}, {'t': 'line1', 'face': 'sweat', 'pose': 'shrug', 'over': .25}]},
          'sfx': [sfx('womp', 'line1.end', .35)]})
S.append({'id': '13', 'set': 'kitchen', 'night': True, 'lines': [vo('So I glued|*nine hundred* together.')], 'hold': .35,
          'cam': {'look': [.2, 3.6, -1], 'd': 19, 'd2': 22, 'f': .48},
          'actors': {'nina': [{'at': [-2.6, 0, 1.4], 'yaw': 60, 'pose': 'offer', 'face': 'angry'}, {'t': .8, 'pose': 'hold', 'face': 'sweat', 'over': .3}, {'t': 1.7, 'pose': 'cheer', 'face': 'wow', 'over': .25}]},
          'props': [{'kind': 'tomato', 'at': [1.5, 0, -.6], 'size': 1.5, 'grow': {'from': 2, 'to': 8.2, 't': .1, 'over': 1.7, 'ease': 'smooth'}, 'shake': .04},
                    {'kind': 'tomato', 'at': [-3.6, 0, -1.6], 'to': [1.2, 3, -.6], 'count': 9, 'arrange': 'scatter', 'gap': 4, 'move': [.2, 1.6], 'arc': 2.5, 't1': 1.7}],
          'fx': [tally('TOMATOES', 40, 900, .2, roll=1.8)], 'sfx': [sfx('pop', .3), sfx('pop', .6), sfx('pop', .9), sfx('riser', 1.0, .45), sfx('slam', 2.15, .5)]})
S.append({'id': '14', 'set': 'square', 'lines': [vo('It cost me|my *car.*')], 'hold': .4,
          'cam': {'pos': [0, 3, 33], 'look': [0, 7, 0], 'pos2': [0, 3, 41], 'look2': [0, 8.5, 0], 'shake': [{'t': 0, 'k': .5}]},
          'actors': {'nina': a(at=[-3.3, 0, 7], yaw=20, pose='shrug', face='cry'), 'walt': [walt(at=[3.3, 0, 7], yaw=-20, pose='cheer', face='wow')]},
          'props': [{'kind': 'tomato', 'at': [0, 0, -4], 'size': 16, 'drop': 0}],
          'crowd': {'n': 36, 'at': [0, 0, 5], 'cols': 12, 'gap': 2.1, 'yaw': 180, 'poses': ['cheer', 'stand', 'panic']},
          'fx': [tally('SPENT', 3900, 9000, .5, prefix='$', y=330, color='#ff8fb1')], 'sfx': [sfx('slam', .25, .7), sfx('ding', 1.2, .3)]})
# the turn
S.append({'id': '15', 'set': 'kitchen', 'night': True, 'lines': [vo('At midnight,|I went to *confess.*')], 'hold': .15,
          'cam': {'look': [0, 3.6, 0], 'd': 20, 'd2': 18.5, 'f': .48},
          'actors': {'nina': [{'at': [-4.4, 0, 1], 'yaw': 75, 'pose': 'walk', 'face': 'worried'}, {'t': 0, 'at': [-2.4, 0, 1], 'over': 1.2, 'ease': 'linear'}, {'t': 1.2, 'pose': 'stand', 'face': 'shock', 'look': [1, 0], 'over': .15}],
                     'walt': [walt(at=[2.4, 0, -.6], yaw=-10, pose='offer', face='sick')]},
          'props': [{'kind': 'bin', 'at': [1.3, 0, .9]}, {'kind': 'tomato', 'at': [1.35, 3.4, 1.0], 'to': [1.3, 1.2, .9], 'count': 5, 'arrange': 'scatter', 'gap': .5, 'each': .25, 'move': [.4, 1.6]}],
          'sfx': [sfx('step', .2, .3), sfx('step', .6, .3), sfx('step', 1.0, .3), sfx('thud', 1.55, .35)], 'music': False})
S.append({'id': '16', 'set': 'kitchen', 'night': True, 'lines': [line('walt', 'I *hate* tomatoes.', speed=1.0)], 'hold': .35, 'music': False,
          'cam': {'on': 'walt', 'd': 8, 'd2': 6.8, 'f': .42, 'az': -6},
          'actors': {'walt': [walt(at=[2.4, 0, -.6], yaw=-10, pose='offer', face='sick'), {'t': 'w:hate', 'face': 'angry', 'pose': 'show', 'over': .15}]},
          'props': [{'kind': 'tomato', 'on': 'walt', 'part': 'handR', 'at': [0, -.1, .3]}]})
S.append({'id': '17', 'set': 'kitchen', 'night': True, 'lines': [vo('He was lying *too.*', wait=.2)], 'hold': .5,
          'cam': {'on': 'nina', 'd': 7.5, 'd2': 6, 'f': .42, 'az': 6},
          'actors': {'nina': [{'at': [-2.4, 0, 1], 'yaw': 15, 'face': 'shock', 'look': [1, 0]}, {'t': 'w:too', 'face': 'sly', 'pose': 'think', 'look': [0, 0], 'over': .2}]},
          'sfx': [sfx('shimmer', 'w:too', .4)]})
S.append({'id': '18', 'set': 'square', 'lines': [line('nina', 'Meet our official|*taster!*')], 'hold': .2,
          'cam': {'pos': [0, 6, 22], 'look': [0, 4, 0], 'pos2': [0, 5.6, 20]},
          'actors': {'nina': [{'at': [-2.2, 1.3, .5], 'yaw': 20, 'pose': 'mic', 'face': 'grin'}, {'t': 'w:taster', 'pose': 'point', 'yaw': 62, 'over': .18, 'ease': 'back'}],
                     'walt': [walt(at=[2.3, 1.3, 0], yaw=-12, pose='stand', face='happy'), {'t': 'w:taster', 'face': 'shock', 'pose': 'panic', 'over': .15}]},
          'props': [{'kind': 'stage', 'at': [0, 0, 0]}, {'kind': 'mic', 'on': 'nina', 'part': 'handR', 'at': [0, .1, .2], 't1': 'w:taster'}, {'kind': 'tomato', 'at': [0, 0, -9], 'size': 10}],
          'crowd': [{'n': 4, 'at': [-6.5, 0, 4], 'cols': 2, 'yaw': 120, 'poses': ['cheer']}, {'n': 4, 'at': [6.5, 0, 4], 'cols': 2, 'yaw': -120, 'poses': ['wave']}], 'sfx': [sfx('boing', 'w:taster', .4)]})
S.append({'id': '19', 'set': 'square', 'lines': [line('mayor', '*Walt! Walt! Walt!*', say='Walt! Walt! Walt!')], 'hold': .2,
          'cam': {'look': [0, 4.6, 0], 'd': 15, 'd2': 13, 'f': .46},
          'actors': {'walt': [walt(at=[0, 1.3, 1], pose='hide', face='sweat', look=[1, 0]), {'t': .7, 'pose': 'hold', 'look': [-1, 0], 'over': .2}]},
          'props': [{'kind': 'stage', 'at': [0, 0, 0]}, {'kind': 'spoon', 'on': 'walt', 'part': 'hands', 'at': [.3, -.6, .35], 'rot': [0, 0, -18], 't0': .7, 'pop': True}, {'kind': 'tomato', 'at': [0, 0, -9], 'size': 10}],
          'crowd': {'n': 26, 'at': [0, 0, -3], 'cols': 13, 'gap': 1.8, 'poses': ['cheer'], 'hop': .4, 'chant': True, 'faces': ['grin', 'wow']},
          'fx': [{'kind': 'confetti'}], 'sfx': [sfx('thud', 0, .5), sfx('thud', .45, .5), sfx('thud', .9, .5), sfx('pop', .7)]})
S.append({'id': '20', 'set': 'square', 'lines': [line('walt', '...*Delicious.*', say='Mm. Delicious.', speed=.95, wait=.45)], 'hold': .3, 'music': False,
          'cam': {'on': 'walt', 'd': 8.2, 'd2': 7.2, 'f': .43},
          'actors': {'walt': [walt(at=[0, 1.3, 1], pose='eat', face='sick'), {'t': 'line1', 'face': 'sweat', 'over': .1}]},
          'props': [{'kind': 'stage', 'at': [0, 0, 0]}, {'kind': 'tomato', 'on': 'walt', 'part': 'handR', 'at': [.1, -.1, .45], 'size': 1.3}, {'kind': 'tomato', 'at': [0, 0, -9], 'size': 10}],
          'fx': [{'kind': 'tag', 'text': '1 OF 900', 't': .15}], 'sfx': [sfx('crunch', .1, .5), sfx('chew', .4, .35)]})
S.append({'id': '21', 'set': 'square', 'lines': [vo('He can *never* stop.')], 'hold': .25,
          'cam': {'pos': [0, 8, 26], 'look': [0, 4.6, -2], 'pos2': [0, 10, 33]},
          'actors': {'walt': [walt(at=[0, 1.3, 1], pose='eat', face='cry')], 'nina': a(at=[-3.4, 1.3, .6], yaw=30, pose='cross', face='proud')},
          'props': [{'kind': 'stage', 'at': [0, 0, 0]}, {'kind': 'tomato', 'on': 'walt', 'part': 'handR', 'at': [.1, -.1, .4]}, {'kind': 'tomato', 'at': [0, 0, -10], 'size': 11},
                    {'kind': 'crate', 'at': [5, 0, 3], 'count': 10, 'arrange': 'heap', 'gap': 1.5, 'each': .08}],
          'crowd': {'n': 30, 'at': [-1, 0, 9], 'cols': 10, 'gap': 1.9, 'yaw': 180, 'poses': ['cheer', 'wave'], 'hop': .2},
          'fx': [tally('LEFT TO EAT', 900, 899, .5, roll=.3, color='#8fe3c0')], 'sfx': [sfx('tick', .5, .6)]})
# payoff: the sticker from second 0
S.append({'id': '22', 'set': 'square', 'lines': [line('walt', 'Wait.', speed=1.0, wait=.55), line('walt', '*Two for a dollar?!*', say='Two for a dollar?!', wait=.25)], 'hold': .7, 'music': False,
          'cam': {'look': [0, 4.9, 1], 'd': 10.5, 'd2': 9.6, 'f': .36, 'punch': [{'t': 'line2', 'k': .84}]},
          'actors': {'walt': [walt(at=[0, 1.3, 1], pose='hold', face='sick', look=[0, 0]), {'t': .25, 'hatOff': 1, 'over': .5}, {'t': 'line1', 'face': 'deadpan', 'look': [0, 1]}, {'t': 'line2', 'face': 'shock', 'look': [0, 1], 'over': .1}]},
          'props': [{'kind': 'stage', 'at': [0, 0, 0]}, {'kind': 'tomato', 'at': [0, 0, -10], 'size': 11}],
          'sfx': [sfx('swish', .25, .4), sfx('tick', 'line1', .5), sfx('slam', 'line2', .55)]})

S.append({'id': '23', 'set': 'square', 'dur': 1.3, 'still': .8, 'music': False,
          'cam': {'on': 'walt', 'part': 'sticker', 'd': 4.6, 'd2': 3.7, 'f': .45},
          'actors': {'walt': [walt(at=[0, 1.3, 1], pose='hold', face='shock', look=[0, 1], hatOff=1)]},
          'props': [{'kind': 'stage', 'at': [0, 0, 0]}],
          'fx': [{'kind': 'rays', 'y': 860, 't': .1}], 'sfx': [sfx('ding', .1, .45)]})

film = {'cast': {'nina': NINA, 'walt': WALT, 'mayor': MAYOR}, 'shots': S}
Path(__file__).with_name('production.json').write_text(json.dumps(film, ensure_ascii=False, indent=1), encoding='utf-8')
