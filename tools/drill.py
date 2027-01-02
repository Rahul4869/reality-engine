"""Counts the letters of one word. Keep Alive and the Films job (kind drill) run it by hand to try the road of a failed job; no film, Sheet, money or message uses it. See docs/CURRENT/SYSTEM.md."""
import sys
def letters(word):
    """How often each letter stands in the word."""
    n = {}
    for c in word: n[c] = n[c] + 1
    return n
if __name__ == "__main__": print("letters:", letters(sys.argv[1]))
