"""The upgrades. ("Notions" is what haberdashers call needles, thread, thimbles and the rest.)"""
import random

NOTIONS = {
    # id: (icon, name, description, how many times it can be taken)
    "thread": ("thread", "LONG THREAD", "Your thread is a third longer", 3),
    "wax": ("wax", "BEESWAX", "The needle glides 15% faster", 2),
    "steel": ("steel", "THIMBLE", "Blocks one snip every 6 seconds", 1),
    "tight": ("tight", "PULL TIGHT", "Loops grab things just outside", 2),
    "wadding": ("wadding", "THICK WADDING", "Nightmares wade slowly over patches", 1),
    "blanket": ("blanket", "SPARE BLANKET", "Tuck the cat in twice over", 1),
    "dash": ("dash", "QUICK STITCH", "Dash again in half the time", 1),
    "slow": ("slow", "DEEP SLEEP", "All nightmares are 12% slower", 2),
    "sticky": ("sticky", "HONEYED THREAD", "Thread slows whatever touches it", 1),
    "fish": ("fish", "DREAM OF FISH", "The cat regains three lives", 99),
}


def OfferNotions(run, count=3):
    pool = [key for key, notion in NOTIONS.items() if run.notions.get(key, 0) < notion[3] and key != "fish"]
    offered = random.sample(pool, min(count, len(pool)))
    if run.lives <= 6 or len(offered) < count:
        offered = offered[:count - 1] + ["fish"]
    # A longer thread is what makes the later hours fun, so make sure nobody goes long without the chance.
    if run.hour == 2 and "thread" in pool and "thread" not in offered:
        offered[0] = "thread"
    random.shuffle(offered)
    return offered
