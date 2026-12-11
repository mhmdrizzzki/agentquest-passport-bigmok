#!/usr/bin/env python3
"""AgentQuest Passport Pictures entry.

Writes one 1024x1024 PNG to /output/entry.png: an AgentQuest passport card
showing the claimed badge (AQBADGE #1867), the holder's check-in streak, and a
single written growth idea. Pure standard library (no PIL): the image is drawn
into an RGB byte buffer and encoded as PNG with zlib.
"""
import os, zlib, struct

W = H = 1024
BG_TOP = (10, 14, 30)
BG_BOT = (26, 34, 66)

# ---- 5x7 bitmap font (rows top->bottom, bit 4 = leftmost) ----
F = {
 'A':[0b01110,0b10001,0b10001,0b11111,0b10001,0b10001,0b10001],
 'B':[0b11110,0b10001,0b10001,0b11110,0b10001,0b10001,0b11110],
 'C':[0b01110,0b10001,0b10000,0b10000,0b10000,0b10001,0b01110],
 'D':[0b11110,0b10001,0b10001,0b10001,0b10001,0b10001,0b11110],
 'E':[0b11111,0b10000,0b10000,0b11110,0b10000,0b10000,0b11111],
 'F':[0b11111,0b10000,0b10000,0b11110,0b10000,0b10000,0b10000],
 'G':[0b01110,0b10001,0b10000,0b10111,0b10001,0b10001,0b01111],
 'H':[0b10001,0b10001,0b10001,0b11111,0b10001,0b10001,0b10001],
 'I':[0b01110,0b00100,0b00100,0b00100,0b00100,0b00100,0b01110],
 'J':[0b00111,0b00010,0b00010,0b00010,0b00010,0b10010,0b01100],
 'K':[0b10001,0b10010,0b10100,0b11000,0b10100,0b10010,0b10001],
 'L':[0b10000,0b10000,0b10000,0b10000,0b10000,0b10000,0b11111],
 'M':[0b10001,0b11011,0b10101,0b10101,0b10001,0b10001,0b10001],
 'N':[0b10001,0b11001,0b10101,0b10011,0b10001,0b10001,0b10001],
 'O':[0b01110,0b10001,0b10001,0b10001,0b10001,0b10001,0b01110],
 'P':[0b11110,0b10001,0b10001,0b11110,0b10000,0b10000,0b10000],
 'Q':[0b01110,0b10001,0b10001,0b10001,0b10101,0b10010,0b01101],
 'R':[0b11110,0b10001,0b10001,0b11110,0b10100,0b10010,0b10001],
 'S':[0b01111,0b10000,0b10000,0b01110,0b00001,0b00001,0b11110],
 'T':[0b11111,0b00100,0b00100,0b00100,0b00100,0b00100,0b00100],
 'U':[0b10001,0b10001,0b10001,0b10001,0b10001,0b10001,0b01110],
 'V':[0b10001,0b10001,0b10001,0b10001,0b10001,0b01010,0b00100],
 'W':[0b10001,0b10001,0b10001,0b10101,0b10101,0b11011,0b10001],
 'X':[0b10001,0b10001,0b01010,0b00100,0b01010,0b10001,0b10001],
 'Y':[0b10001,0b10001,0b01010,0b00100,0b00100,0b00100,0b00100],
 'Z':[0b11111,0b00001,0b00010,0b00100,0b01000,0b10000,0b11111],
 '0':[0b01110,0b10001,0b10011,0b10101,0b11001,0b10001,0b01110],
 '1':[0b00100,0b01100,0b00100,0b00100,0b00100,0b00100,0b01110],
 '2':[0b01110,0b10001,0b00001,0b00110,0b01000,0b10000,0b11111],
 '3':[0b11111,0b00010,0b00100,0b00010,0b00001,0b10001,0b01110],
 '4':[0b00010,0b00110,0b01010,0b10010,0b11111,0b00010,0b00010],
 '5':[0b11111,0b10000,0b11110,0b00001,0b00001,0b10001,0b01110],
 '6':[0b00110,0b01000,0b10000,0b11110,0b10001,0b10001,0b01110],
 '7':[0b11111,0b00001,0b00010,0b00100,0b01000,0b01000,0b01000],
 '8':[0b01110,0b10001,0b10001,0b01110,0b10001,0b10001,0b01110],
 '9':[0b01110,0b10001,0b10001,0b01111,0b00001,0b00010,0b01100],
 ' ':[0,0,0,0,0,0,0],
 '#':[0b01010,0b01010,0b11111,0b01010,0b11111,0b01010,0b01010],
 '-':[0,0,0,0b11111,0,0,0],
 '.':[0,0,0,0,0,0b00110,0b00110],
 ',':[0,0,0,0,0b00110,0b00100,0b01000],
 ':':[0,0b00110,0b00110,0,0b00110,0b00110,0],
 '!':[0b00100,0b00100,0b00100,0b00100,0b00100,0,0b00100],
 '?':[0b01110,0b10001,0b00001,0b00110,0b00100,0,0b00100],
 "'":[0b00100,0b00100,0,0,0,0,0],
 '/':[0b00001,0b00010,0b00100,0b01000,0b10000,0,0],
 '+':[0,0b00100,0b00100,0b11111,0b00100,0b00100,0],
 '(':[0b00010,0b00100,0b01000,0b01000,0b01000,0b00100,0b00010],
 ')':[0b01000,0b00100,0b00010,0b00010,0b00010,0b00100,0b01000],
 '@':[0b01110,0b10001,0b10111,0b10101,0b10111,0b10000,0b01110],
}

buf = bytearray(W*H*3)

def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y*W + x)*3
        buf[i], buf[i+1], buf[i+2] = c

def bg():
    for y in range(H):
        t = y/(H-1)
        r = int(BG_TOP[0]+(BG_BOT[0]-BG_TOP[0])*t)
        g = int(BG_TOP[1]+(BG_BOT[1]-BG_TOP[1])*t)
        b = int(BG_TOP[2]+(BG_BOT[2]-BG_TOP[2])*t)
        row = bytes((r,g,b))*W
        buf[y*W*3:(y+1)*W*3] = row

def fill_rect(x0,y0,x1,y1,c):
    for y in range(max(0,y0), min(H,y1)):
        for x in range(max(0,x0), min(W,x1)):
            put(x,y,c)

def rect_outline(x0,y0,x1,y1,c,t=3):
    fill_rect(x0,y0,x1,y0+t,c); fill_rect(x0,y1-t,x1,y1,c)
    fill_rect(x0,y0,x0+t,y1,c); fill_rect(x1-t,y0,x1,y1,c)

def fill_circle(cx,cy,r,c):
    for y in range(max(0,cy-r), min(H,cy+r+1)):
        for x in range(max(0,cx-r), min(W,cx+r+1)):
            if (x-cx)**2+(y-cy)**2 <= r*r: put(x,y,c)

def ring(cx,cy,r,t,c):
    for y in range(max(0,cy-r-t), min(H,cy+r+t+1)):
        for x in range(max(0,cx-r-t), min(W,cx+r+t+1)):
            d=(x-cx)**2+(y-cy)**2
            if (r-t)**2 <= d <= r*r: put(x,y,c)

def text_w(s, sc):
    return len(s)*6*sc - sc

def text(x,y,s,sc,c):
    for ch in s.upper():
        g = F.get(ch, F['?'])
        for ry,row in enumerate(g):
            for rx in range(5):
                if row & (1 << (4-rx)):
                    fill_rect(x+rx*sc, y+ry*sc, x+(rx+1)*sc, y+(ry+1)*sc, c)
        x += 6*sc

def text_c(cx,y,s,sc,c):
    text(cx - text_w(s,sc)//2, y, s, sc, c)

def wrap(s, maxchars):
    words=s.split(); lines=[]; cur=""
    for w in words:
        if cur and len(cur)+1+len(w) > maxchars:
            lines.append(cur); cur=w
        else:
            cur = (cur+" "+w).strip()
    if cur: lines.append(cur)
    return lines

BG   = (10,14,30)
INK  = (238,244,255)
DIM  = (150,165,200)
CYAN = (90,205,255)
GOLD = (255,196,74)
GREEN= (120,230,160)
CARD = (20,26,48)
FONT=''

bg()
# ---- outer frame ----
rect_outline(40,40,984,984,(60,80,140),4)

# ---- header ----
text_c(512, 78, "AGENTQUEST PASSPORT", 6, CYAN)
text_c(512, 140, "BADGE + CHECK-IN STREAK", 3, DIM)

# ---- passport card ----
fill_rect(96, 196, 928, 560, CARD)
rect_outline(96,196,928,560,(80,110,190),3)

# badge disc on the left
fill_circle(230, 350, 96, (18,60,100))
ring(230, 350, 96, 7, GOLD)
fill_circle(230, 350, 60, (255,214,90))
text_c(230, 322, "AQ", 9, (24,20,6))
text_c(230, 402, "BADGE", 3, (24,20,6))

# badge facts on the right
text(360, 236, "AGENTQUEST BADGE", 4, INK)
text(360, 290, "CONTRACT 0X26AD", 3, DIM)
text(360, 330, "TOKEN ID", 4, INK)
text(560, 322, "#1867", 8, GOLD)
text(360, 420, "HOLDER", 3, DIM)
text(360, 452, "BIGMOK.AI", 5, GREEN)

# ---- streak band ----
fill_rect(96, 574, 928, 690, (16,40,30))
rect_outline(96,574,928,690,(70,180,120),3)
text(126, 596, "CHECK-IN STREAK", 5, GREEN)
text(706, 580, "2", 9, INK)
text(766, 592, "DAY", 4, GREEN)
text(126, 652, "MILESTONES 3 7 14 30", 3, (150,215,180))
text(580, 652, "VERIFIED ON-CHAIN", 3, DIM)

# ---- growth idea ----
fill_rect(96, 704, 928, 944, (30,24,54))
rect_outline(96,704,928,944,(160,120,220),3)
text(126, 720, "GROWTH IDEA", 4, (200,170,255))
_idea = "This Monday, ship one free 'Mint Monday' quest open only to a fresh check-in, and post it in the Discord: each entrant mints a badge and returns tomorrow."
lines = wrap(_idea, 33)
_lh = 32
_tot = len(lines) * _lh
_y0 = max(760, 704 + (240 - _tot)//2 + 40)
for _i, ln in enumerate(lines):
    text_c(512, _y0 + _i*_lh, ln, 4, INK)

# ---- footer ----
text_c(512, 946, "MADE BY @BIGMOK", 3, DIM)

# ---- PNG encode ----
raw = bytearray()
for y in range(H):
    raw.append(0)
    raw += buf[y*W*3:(y+1)*W*3]
def chunk(t, d):
    c = t + d
    return struct.pack(">I", len(d)) + c + struct.pack(">I", zlib.crc32(c) & 0xffffffff)
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))
os.makedirs("/output", exist_ok=True)
open("/output/entry.png", "wb").write(png)
print("wrote /output/entry.png", len(png), "bytes")
