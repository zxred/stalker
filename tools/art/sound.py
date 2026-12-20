"""Produce the recorder's sound effects from deterministic excitation and resonances."""
from pathlib import Path
import wave
import numpy as np
from scipy import signal

OUT = Path(__file__).resolve().parents[2] / ".flax-stage/bake/Media"
RATE = 44100
rng = np.random.default_rng(19700126)


def time(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def noise(t, low, high):
    filt = signal.butter(3, (low, high), btype="bandpass", fs=RATE, output="sos")
    out = signal.sosfilt(filt, rng.standard_normal(len(t)))
    return out / (np.std(out) + 1e-10)


def save(name, pcm, peak=.86):
    out = np.asarray(pcm, np.float64)
    out -= out.mean(axis=0)
    out *= peak / max(1e-8, np.abs(out).max())
    with wave.open(str(OUT / (name + ".wav")), "wb") as w:
        w.setparams((1 if out.ndim == 1 else out.shape[1], 2, RATE, 0, "NONE", "NONE"))
        w.writeframes((out * 32767).astype("<i2").tobytes())


def switch():
    t = time(.265)
    y = np.zeros_like(t)
    for start, freq, gain in ((.002, 3060, .39), (.013, 1540, 1), (.036, 2270, .49), (.042, 780, .29)):
        x = np.maximum(0, t-start)
        p = x * np.pi * 2 * freq
        ring = .78*np.sin(p) + .36*np.sin(1.63*p) + .36*np.sin(.243*p)
        y += gain * (x > 0) * (noise(t, 480, 10500) * np.exp(-x*770) + ring * np.exp(-x*166))
    save("Switch", y, .68)


def impulse(room):
    """Sparse geometric first reflections followed by a frequency-dependent diffuse field."""
    rt = {"Booth": .64, "Foyer": 1.36, "Hall": 2.71}[room]
    t = time(rt * .81)
    response = np.zeros_like(t)
    response[0] = 1
    paths = {"Booth": (3.4,4.7,6.6,8.75,11.8), "Foyer": (5.8,9.3,14,20.2,28),
             "Hall": (10.4,15.7,21.6,27.8,37.2,41.7,58.4)}[room]
    for i, length in enumerate(paths):
        response[int((length+rng.uniform(-.26,.26))*RATE/343)] += (-1)**i * .23*.79**i
    onset = np.clip((t-.012*rt)/(.032*rt),0,1)
    diffuse = (noise(t,88,2150)*np.exp(-6.9*t/rt) +
               .42*noise(t,2150,8310)*np.exp(-14*t/rt)) * onset
    return response + diffuse * (.51 if room == 'Hall' else .32) / np.linalg.norm(diffuse)


def strike(t, start, frequency, duration, glide=0):
    x = np.maximum(0,t-start)
    return np.sin(2*np.pi*x*(frequency + glide*x/2)) * np.exp(-x/duration)


def footing(kind, variant):
    t = time(.59)
    shoe = rng.uniform(.93,1.08)
    y = np.zeros_like(t)
    for start, weight in ((.002,1),(.083+variant*.009,.68)):
        x = np.maximum(t-start,0)
        y += weight*(noise(t,49,188)*.44 + noise(t,156,847)*.3)*np.exp(-x*39)*np.minimum(1,x*985)
        y += weight*strike(t,start,95*shoe,.041,-390)*.51
        y += .18*noise(t,940,4200)*np.exp(-((x-.017)/.012)**2)*(x>0)
    if kind == "Concrete":
        for i in range(37):
            start = rng.uniform(.04,.246)
            x = np.maximum(t-start,0)
            y += noise(t,1200,8800)*(x>0)*np.exp(-x*562)*rng.uniform(.016,.099)
        y += .15*noise(t,320,2800)*np.exp(-((t-.147)/.054)**2)
    if kind == "Water":
        y *= .67
        y += .33*noise(t,670,7000)*np.exp(-((t-.063)/.056)**2)*np.minimum(1,t*120)
        y += .3*noise(t,146,810)*np.exp(-((t-.176)/.057)**2)
        for i in range(51):
            start = rng.uniform(.029,.428)
            freq = rng.uniform(270,3710)
            y += strike(t,start,freq,rng.uniform(.004,.016),freq*rng.uniform(13,42))*rng.uniform(.035,.186)
    if kind == "Glass":
        for i in range(39):
            freq = rng.choice([1690,2711,3013,3740,4851,6424])*rng.uniform(.95,1.06)
            start = rng.uniform(.011,.287)
            y += strike(t,start,freq,rng.uniform(.006,.045))*rng.uniform(.054,.235)
            y += strike(t,start+.001,freq*1.61,.011)*.07
        y += .23*noise(t,4130,14600)*np.exp(-((t-.112)/.047)**2)
    if kind == "Wood":
        for f,level in ((123,.51),(216,.33),(471,.16),(993,.09)):
            y += level*strike(t,.012,f*shoe,.092)
            y += level*.63*strike(t,.11,1.08*f*shoe,.071)
        y += strike(t,.083,479,.143,1120)*(.072+.039*np.sin(t*131))
    y *= np.clip((t[-1]-t)*33,0,1)
    return np.tanh(y*1.08)


def ambience():
    # Build a seamless bed, reserving discrete drips and creaks for 3D emitters.
    t = time(25)
    rumble = noise(t,31,96)*.27 + noise(t,105,317)*.19
    wind = (rumble + .087*noise(t,510,1182)) * (.68+.21*np.sin(t*1.14)+.13*np.sin(t*2.7+.51))
    wind += .045*np.sin(2*np.pi*273*t+3.1*np.sin(t*3))*np.exp(-((t-11)/3.2)**2)
    air = noise(t,1780,15800)*.061 + noise(t,206,761)*.036 + .024*rumble
    air += np.sin(2*np.pi*47.86*t)*.018
    def loop(source):
        blend = RATE
        a = np.linspace(0,np.pi/2,blend)
        result = source[:-blend].copy()
        result[:blend] = result[:blend]*np.sin(a)+source[-blend:]*np.cos(a)
        return result
    save("Wind",np.column_stack((loop(wind+.061*noise(t,72,525)),loop(wind+.061*noise(t,72,525)))),.69)
    save("Recorder",loop(air),.67)
    for i in range(3):
        t = time(.69)
        f = rng.uniform(660,1550)
        splash = strike(t,.002,f,.042,f*16)+.28*strike(t,.017,f*1.62,.038,f*20)
        splash += .11*noise(t,2400,8100)*np.exp(-((t-.014)/.009)**2)
        if i%2:
            splash += .53*strike(t,.243,f*.79,.036,f*14)
        save("DistantDrop"+str(i),signal.fftconvolve(splash,impulse("Hall")))
    for i in range(2):
        t = time(2.4)
        sweep = rng.uniform(113,225)*t+4.4*t*t+.48*np.sin(13*t)+.024*np.sin(73*t)
        flex = np.exp(-((t-.64)/.421)**2)*np.clip(t*16,0,1)
        sound = (.33*noise(t,101,611)+np.sin(2*np.pi*sweep)+.39*np.sin(2*np.pi*2.75*sweep))*flex
        sound += strike(t,1.104,449,.32)*1.17+strike(t,1.141,821,.21)*.72
        sound += noise(t,210,4891)*np.exp(-((t-1.11)/.018)**2)
        save("DistantSteel"+str(i),signal.fftconvolve(sound,impulse("Hall")))
    t = time(1.63)
    crumble = np.zeros_like(t)
    for i in range(43):
        start = rng.uniform(.01,1.367)
        f = rng.uniform(440,2511)
        crumble += rng.uniform(.04,.29)*strike(t,start,f,.015,-4780)
        crumble += .04*noise(t,300,8280)*np.exp(-((t-start)/.004)**2)
    save("DistantPlaster",signal.fftconvolve(crumble,impulse("Foyer")))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    switch()
    for surface in ("Concrete", "Water", "Glass", "Wood"):
        for n in range(4):
            step = footing(surface,n)
            for room in ("Foyer","Hall","Booth"):
                left = signal.fftconvolve(step,impulse(room))
                right = signal.fftconvolve(step,impulse(room))
                save("Step"+room+surface+str(n),np.column_stack((left,right)))
    ambience()
