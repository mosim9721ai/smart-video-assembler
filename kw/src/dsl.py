"""Episode direction DSL.

    L(line_id, *commands)      - commands are timed relative to that line's start
    at=  float seconds into the line | "word" | "word#2" (2nd occurrence) | "line:word" | "end" | "end-0.3"
         | "word+0.2" | "word.end" (end of that word)

Commands
    Scene(kind, trans="cut"|"whip"|"flash"|"zoom"|"fade"|"none", **params)   new shot (ground scene or "map")
    Cam(x, y, z, dur, ease)       camera move. ground: world units + zoom.  map: lon, lat, width in degrees lon
    Actor(name, ball, x, y, size, hat=..., facing=, voice=, expr=, pose=, hold=, layer=, enter=)
    Do(name, action, **kw)        hop, tremble, move(x,y), walk(x,y), pose(p), expr(e), look(x,y|at=name),
                                  hold(prop), face(dir), fx(kind) [sweat anger bang question hearts zz blush tint],
                                  enter(style), exit(style), rot(angle), scale(s), mouth(open)
    M(kind, cam=False, **p)       prop / graphic.  cam=True: anchored to the scene/camera world;
                                  cam=False: HUD (screen space)
    Sfx(name, gain=1.0)           sound effect
    Shake(amp, dur)               camera shake
    Fx(kind, dur, **p)            post effect: flash, rewind, vignette, freeze, dim
    Music(style)                  score section: tension comic sneaky march anthem victory sad stop hit calm
"""


class Cmd(dict):
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k)


def _c(kind, at=0.0, dur=None, **kw):
    return Cmd(kind=kind, at=at, dur=dur, **kw)


def L(line_id, *cmds):
    return dict(line=line_id, cmds=list(cmds))


def Scene(kind, at=0.0, trans="cut", tdur=None, **params):
    return _c("scene", at=at, scene=kind, trans=trans, tdur=tdur, params=params)


def Cam(x=None, y=None, z=None, at=0.0, dur=0.6, ease="io", rot=None):
    return _c("cam", at=at, dur=dur, x=x, y=y, z=z, ease=ease, rot=rot)


def Actor(name, ball, x, y, size, at=0.0, hat=None, facing=1, layer=0, voice=None, expr="neutral",
          pose="idle", hold=None, enter=None, **kw):
    return _c("actor", at=at, name=name, ball=ball, x=x, y=y, size=size, hat=hat, facing=facing, layer=layer,
              voice=voice, expr=expr, pose=pose, hold=hold, enter=enter, extra=kw)


def Do(name, action, at=0.0, dur=None, **kw):
    return _c("do", at=at, dur=dur, name=name, action=action, args=kw)


def M(kind, cam=False, at=0.0, dur=None, **p):
    return _c("prop", at=at, dur=dur, prop=kind, cam=cam, p=p)


def Sfx(name, at=0.0, gain=1.0, dur=None):
    return _c("sfx", at=at, name=name, gain=gain, dur=dur)


def Shake(amp=12.0, at=0.0, dur=0.35):
    return _c("shake", at=at, dur=dur, amp=amp)


def Fx(kind, at=0.0, dur=0.3, **p):
    return _c("fx", at=at, dur=dur, fx=kind, p=p)


def Music(style, at=0.0, gain=1.0):
    return _c("music", at=at, style=style, gain=gain)


def Punch(amt=0.06, at=0.0):
    """Camera zoom punch (accent) at a moment."""
    return _c("punch", at=at, amt=amt)
