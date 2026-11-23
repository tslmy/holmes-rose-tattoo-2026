import sys
def talk_first(): return "rclick 246 280\nwaitframes 25\nverb Talk\nwaitframes 100\n"
def adv(n=10): return "click 330 320\nwaitframes 80\n"*n
def save(slot_y, name):
    s="rclick 560 420\nwaitframes 20\nverb Options\nwaitframes 30\nclick 500 306\nwaitframes 60\n"
    s+=f"click 260 {slot_y}\nwaitframes 30\n"
    for c in name: s+=f"key {c}\n"
    s+="waitframes 10\nkey return\nwaitframes 90\n"
    return s
