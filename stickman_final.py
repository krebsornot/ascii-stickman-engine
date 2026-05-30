#!/usr/bin/env python3
import sys, os, time, math, random

try:
    import curses
except ImportError:
    import subprocess
    print("Installiere windows-curses...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "windows-curses"])
    import curses

SPRITES = {
    "idle":         [[" O ", "/|\\", "/ \\"], [" O ", "/|\\", "/  "]],
    "walk_right":   [[" O ", "/|\\", "/ \\"], [" O ", "\\|/", " /\\"], [" O ", "/|\\", "\\ /"], [" O ", "\\|/", "/\\ "]],
    "walk_left":    [[" O ", "/|\\", "/ \\"], [" O ", "\\|/", "/\\ "], [" O ", "/|\\", "\\ /"], [" O ", "\\|/", " /\\"]],
    "jump":         [[" O ", "\\|/", " | "], [" O ", "-|-", " V "]],
    "fall":         [[" O ", "-|-", " A "]],
    "attack_right": [[" O ", "/|=", "/ \\"], [" O ", "/|~", "/ \\"], [" O ", "/|-", "/ \\"]],
    "attack_left":  [[" O ", "=|\\", "/ \\"], [" O ", "~|\\", "/ \\"], [" O ", "-|\\", "/ \\"]],
    "defend":       [[" O ", "[|\\", "/ \\"], [" O ", "[| ", "/ \\"]],
    "die":          [[" O ", "/|\\", "/ \\"], [" o ", " |\\", "/ \\"], [" _ ", "--|", " |"], ["___", "-o-", "   "], ["   ", "-o-", "   "]],
    "charge":       [[" O ", "\\|/", " | "], ["*O*", "\\|/", " | "], ["*O*", "-|-", " | "], ["(O)", "-|-", "/ \\"]],
    "mega_fire":    [["(O)", "/=>", "/ \\"], ["(O)", "/==", "/ \\"], ["[O]", "/=~", "/ \\"], ["[O]", "/~~", "/ \\"]],
    "dash_prep":    [["!O!", "=|=", "/ \\"], [">O<", "=|=", "/=\\"]],
    "dash_run":     [[" O>", "-D>", " >>"], [" O>", "=D>", ">>/"]],
    "dash_strike":  [["\\O/", "=X=", "/ \\"], ["/O\\", "-X-", "\\ /"], ["(O)", ">>>", "==>"]],
    "dash_end":     [[" O ", "\\|/", "/ \\"], [" O ", "/|\\", "\\ /"]],
    "omega_charge": [["[O]", "|||", "/ \\"], ["[O]", "|||", "/|\\"], ["{O}", "|||", "/|\\"], ["{O}", "|X|", "/|\\"]],
    "omega_fire":   [["*O*", "=X=", "/ \\"], ["#O#", "XXX", "/|\\"], ["@O@", "###", "/ \\"]],
    "omega_end":    [[" O ", "...", "/ \\"], [" O ", "/|\\", "/ \\"]],
}
SPRITE_W = 3
SPRITE_H = 3
GRAVITY = 0.55
JUMP_FORCE = -3.8
MOVE_SPEED = 1.8
SUN_RAYS = [[" \\|/ ", " --O-- ", " /|\\ "],[" -|\\ ", "  -O/  ", "  /|- "],["  /|- ", "  \\O-  ", " -|\\ "],["  /|/ ", " \\-O-/ ", "  \\|\\ "]]
CLOUDS = [[" .--. ", " ( )  ", " `--' "],[" .----.", "( )  ", " `----' "],[" .--. ", "( ) .", " `--'`-'"]]
TREE_BIG   = [" &&& ", " &&&&& ", " &&&&&&& ", "&&&&&&&&&", "  |||  ", "  |||  "]
TREE_SMALL = [" &&& ", " &&&&& ", "&&&&&&&", "  |||  ", "  |||  "]
TREE_PINE  = ["   ^   ", "  /A\\  ", " /AAA\\ ", "/AAAAA\\", "  |||  ", "  |||  "]
FLOWERS    = [[" ,', ", "  Y  ", "  |  "], [" ','.", "  Y  ", "  |  "]]
GRASS_TUFTS= [",,", "vv", "ww", "^^", "\"\""]
MOUNTAIN   = [" /\\ ", " /  \\ ", " /  /\\ \\ ", " /  /\\  \\ ", "/        \\"]
BIRD_FRAMES= [["v v"], [" v "]]
HOUSE = ["      /\\      ","     /  \\     ","    /    \\    ","   /______\\   ","  |  ____  |  ","  | |    | |  ","  | |    | |  ","  |_|____|_|  "]
CHIMNEY=[" |=| ", " | | "]
WINDOW_LIT = "[**]"
WINDOW_DARK = "[  ]"
FENCE_POST = "|"
FENCE_TOP = "^"
STONES = [" ___ ", "( o )", " --- "]
STONE_SMALL = [".-.", "(_)"]
LANTERN = [" (o) ", "  |  ", " _|_ "]
BUSH = [" (@@@) ", "(@@@@@@)"]

class Particle:
    def __init__(self,x,y,char,life,dx=0.0,dy=-0.3,color_id=6):
        self.x=float(x); self.y=float(y); self.char=char; self.life=life; self.max_life=life; self.dx=dx; self.dy=dy; self.color_id=color_id
    def update(self):
        self.x+=self.dx; self.y+=self.dy; self.dy+=0.08; self.life-=1; return self.life>0

class World:
    def __init__(self,max_x,max_y,ground_y):
        self.max_x=max_x; self.max_y=max_y; self.ground_y=ground_y; self._place_objects()
    def _place_objects(self):
        mx=self.max_x; gy=self.ground_y
        self.clouds=[[8,8,0,0.02],[mx//2-5,6,1,0.015],[mx-30,9,2,0.025]]
        positions=[6,mx//4,mx//2-4,mx*3//4,mx-16]; arts=[0,2,1,0,2]
        self.trees=[(max(2,min(px,mx-12)),art) for px,art in zip(positions,arts)]
        self.flowers=[(random.randint(4,max(8,mx-8)),random.randint(0,4),random.randint(0,1)) for _ in range(max(8,mx//10))]
        self.grass=[(random.randint(2,max(4,mx-4)),random.choice(GRASS_TUFTS)) for _ in range(max(10,mx//5))]
        self.birds=[[random.uniform(0,mx),random.randint(7,12),random.uniform(0.3,0.7)] for _ in range(3)]
        self.mountains=[(mx//4-9,gy-len(MOUNTAIN)-1),(mx*3//4-9,gy-len(MOUNTAIN)-1)] if mx>=80 else []
        self.house_x=max(4,min(mx*2//3,mx-len(HOUSE[0])-4)); self.house_y=gy-len(HOUSE)
        self.fence_positions=list(range(max(2,self.house_x-14),self.house_x-1,3))
        self.lantern_positions=[max(2,self.house_x-4),min(mx-6,self.house_x+len(HOUSE[0])+1)]
        self.stones=[(random.randint(3,max(4,mx//2-6)),random.choice([0,1])) for _ in range(3)]
        self.bush_x=self.house_x+len(HOUSE[0])+2
        self.moon_x=max(12,int(mx*0.82)); self.moon_y=10
        self.balloon_x=max(8,mx//6); self.balloon_y=29
        self.zeppelin_x=max(20,mx*3//5); self.zeppelin_y=28
        self.eclipse_timer=0
        self.glitch_timer=0
        self.eye_shards=[]
        self.moon_phase=0
        self.shooting_stars=[[random.uniform(0,mx),random.uniform(8,18),random.uniform(1.5,2.8)] for _ in range(4)]
        self.starfield=[(random.randint(2,max(4,mx-4)),random.randint(4,14),random.choice([".",".","*"])) for _ in range(max(30,mx//3))]
        self.cloud_band=[[random.uniform(0,mx),random.randint(24,30),random.uniform(0.02,0.06)] for _ in range(max(6,mx//20))]
        self.rain=[ [random.uniform(1,mx-3), random.uniform(9,gy-6), random.uniform(0.9,1.6)] for _ in range(max(36,mx//3)) ]
    def update(self,tick,max_x,max_y,ground_y):
        self.max_x=max_x; self.max_y=max_y; self.ground_y=ground_y
        for c in self.clouds: c[0]=(c[0]+c[3])%(max_x+10)
        for b in self.birds: b[0]=(b[0]+b[2])%(max_x+4)
        for s in self.shooting_stars:
            s[0]+=s[2]; s[1]+=s[2]*0.18
            if s[0]>max_x+10 or s[1]>ground_y-2:
                s[0]=-10; s[1]=random.uniform(26,32); s[2]=random.uniform(1.5,2.8)
        for cb in self.cloud_band: cb[0]=(cb[0]+cb[2])%(max_x+8)
        self.balloon_x=(self.balloon_x+0.03)%(max_x+12)
        self.zeppelin_x=(self.zeppelin_x-0.02)
        if self.zeppelin_x < -24:
            self.zeppelin_x = max_x + 8
        if tick % 900 == 0:
            self.eclipse_timer = 130
        elif tick % 520 == 0:
            self.glitch_timer = 24
        if self.eclipse_timer > 0:
            self.eclipse_timer -= 1
        if self.glitch_timer > 0:
            self.glitch_timer -= 1
        self.eye_shards=[s for s in self.eye_shards if s[2]>0]
        if tick % 28 == 0 and len(self.eye_shards) < 14:
            self.eye_shards.append([random.randint(-20,20), random.randint(-10,10), random.randint(30,60), random.choice(['/','\\','*','.','+'])])
        for s in self.eye_shards:
            s[2] -= 1
            if s[3] in ('/','\\'):
                s[0] += random.choice([-1,0,1])
                s[1] += random.choice([-1,0,1])
        for drop in self.rain:
            drop[0]-=0.10
            drop[1]+=drop[2]
            if drop[1]>ground_y+2 or drop[0]<1:
                drop[0]=random.uniform(2,max_x-3)
                drop[1]=random.uniform(8,14)
                drop[2]=random.uniform(0.9,1.6)
        self.moon_phase=(tick//24)%6
    def _draw_illuminati_symbol(self,stdscr,C,tick):
        mx=self.max_x
        symbol=[
            "                 /\\                 ",
            "                /  \\                ",
            "               / /\\ \\               ",
            "              / /  \\ \\              ",
            "             / / () \\ \\             ",
            "            / /  --  \\ \\            ",
            "           /_/________\\_\\           ",
        ]
        x=max(2,mx//2-18)
        y=12
        # äußere Aura-Ringe
        aura1=[
            "          .       *        .       ",
            "      .       .-^^^^^^-.       .   ",
            "    *      .-'  .--.    '-.      * ",
            "         .'   .`    `.     '.      ",
        ]
        aura2=[
            "      .       .        .       .   ",
            "   .      *      .       *        ",
            "      *        .      *        .  ",
        ]
        for i,row in enumerate(aura1):
            safe_addstr(stdscr,y-4+i,x-2,row,C[6] if (tick//4+i)%2==0 else C[5])
        for i,row in enumerate(symbol):
            color=(C[3]|curses.A_BOLD) if i<6 else (C[7]|curses.A_BOLD)
            safe_addstr(stdscr,y+i,x,row,color)
        # horizontale Aura-Wellen
        wave_y=y+2
        for off in range(0,24,3):
            safe_addch(stdscr,wave_y,x-8+off,'~' if (tick+off)%4<2 else '.',C[5])
            safe_addch(stdscr,wave_y,x+28+off,'~' if (tick+off)%4<2 else '.',C[5])
        # vertikale Strahlen
        for j in range(1,7):
            safe_addch(stdscr,y-1-j,x+17,'|',C[3] if j%2 else C[7])
            safe_addch(stdscr,y+7+j,x+17,'|',C[3] if j%2 else C[7])
        # diagonale Glows
        glow_points=[(-6,-1),(-8,1),(-10,3),(34,-1),(36,1),(38,3),(-4,8),(32,8)]
        for dx,dy in glow_points:
            safe_addch(stdscr,y+dy,x+dx,'*' if (tick//3)%2==0 else '.',C[6]|curses.A_BOLD)
        for i,row in enumerate(aura2):
            safe_addstr(stdscr,y+8+i,x-1,row,C[5] if (tick//5+i)%2==0 else C[1])
        for sx,sy,life,ch in self.eye_shards:
            col=C[6]|curses.A_BOLD if life % 4 < 2 else C[5]
            safe_addch(stdscr,y+3+sy,x+17+sx,ch,col)
    def _draw_moon(self,stdscr,C,tick):
        moon_chars=[["   _..._   "," .:::::::. "," ::::::::: "," ::::::::: "," `:::::::' ","   `-:-'   "],["   _..._   "," .::   ::. "," ::  .  :: "," ::     :: "," `::. .::' ","   `-:-'   "],["   _..._   "," .::     . "," ::   o   "," ::       "," `::.   .' ","   `-:-'   "],["   _..._   "," .::  .:: "," ::  :::  "," ::  :::  "," `::.::' ","   `-:-'   "],["   _..._   "," .::   ::. "," ::  .  :: "," ::     :: "," `::. .::' ","   `-:-'   "],["   _..._   "," .:::::::. "," ::::::::: "," ::::::::: "," `:::::::' ","   `-:-'   "]]
        sprite=moon_chars[self.moon_phase]; x=max(2,self.moon_x); y=self.moon_y
        for i,line in enumerate(sprite): safe_addstr(stdscr,y+i,x,line,C[7]|curses.A_BOLD)
        left_dx = -8 + int(math.sin(tick*0.05)*1)
        right_dx = 16 + int(math.sin(tick*0.05 + 1.7)*1)
        left_dy = 1 + int(math.sin(tick*0.035)*1)
        right_dy = 1 + int(math.sin(tick*0.035 + 1.2)*1)
        left_shard = [
            '  /\  ',
            ' <  > ',
            '  \/  '
        ]
        right_shard = [
            '  /\  ',
            ' <  > ',
            '  \/  '
        ]
        lc = C[5]|curses.A_BOLD if tick%6<3 else C[6]|curses.A_BOLD
        rc = C[6]|curses.A_BOLD if tick%6<3 else C[7]|curses.A_BOLD
        for i,row in enumerate(left_shard):
            safe_addstr(stdscr, y+left_dy+i, x+left_dx, row, lc)
        for i,row in enumerate(right_shard):
            safe_addstr(stdscr, y+right_dy+i, x+right_dx, row, rc)
    def _draw_sky_details(self,stdscr,C,tick):
        for sx,sy,ch in self.starfield:
            if sy<self.ground_y-10 and (sx+sy)%3==0:
                blink=(sx+tick//16)%9
                col=C[7] if blink in (0,1) else C[1]
                safe_addch(stdscr,sy,int(sx),'.' if ch != '*' else '*',col)
        # leichter blauer Regen, bewusst dezent und nicht vollflächig
        for i,drop in enumerate(self.rain):
            x=int(drop[0]); y=int(drop[1])
            if 9 <= y < self.ground_y-1 and 1 <= x < self.max_x-2:
                if i % 3 == 0:
                    safe_addch(stdscr,y,x,'|',C[5])
                    safe_addch(stdscr,y+1,x-1 if x>1 else x,'.',C[1])
                elif i % 3 == 1:
                    safe_addch(stdscr,y,x,'/',C[5])
                else:
                    safe_addch(stdscr,y,x,'.',C[5])
    def _draw_cosmic_event(self,stdscr,C,tick):
        if self.eclipse_timer <= 0 and self.glitch_timer <= 0:
            return
        mx=self.max_x
        if self.eclipse_timer > 0:
            band='~' * max(10,mx-2)
            safe_addstr(stdscr, 9, 1, band[:mx-2], C[4] if (tick//3)%2==0 else C[6])
            safe_addstr(stdscr, 10, max(0,mx//2-11), '<< ECLIPSE MODE >>', C[4]|curses.A_BOLD)
        elif self.glitch_timer > 0:
            safe_addstr(stdscr, 10, max(0,mx//2-10), '[RIFT DISTORTION]', C[6]|curses.A_BOLD)
            for dx in range(0, min(mx-2, 30), 3):
                safe_addch(stdscr, 11 + (dx % 2), max(1,mx//2-15+dx), random.choice(['#','*','/','\\']), C[5])

    def _draw_mountains(self,stdscr,C,tick):
        gy=self.ground_y; mx=self.max_x
        back_massif = [
            "                         .      /\         .                       ",
            "                    .       .  /  \    .         .                ",
            "                .      /\    /    \      /\                    ",
            "            .       . /  \  /      \  . /  \       .            ",
            "        .      /\   /    \/        \/\/    \   .               ",
            "   .   /  \__/  \/                              \__             ",
        ]
        massif = [
            "                                /\\                                   ",
            "                               /  \\            _                    ",
            "                      _       /    \\        .'/ \\                  ",
            "                  .-'/ \\     / /\\   \\    .' /   \\      _          ",
            "             _.-'/  /   \\   / /  \\   \\ .'  / /\\  \\  .'/ \\       ",
            "         _.-'/   / /\   \_/ /    \   /   / /  \   \/ /   \      ",
            "     _.-'   /   / /  \\     /  /\\  \\ /   / /    \\    / /\\  \\    ",
            "  .-'      /___/ /____\\___/__/  \\__/___/ /______\\__/ /  \\__\\   ",
        ]
        foothills = [
            "        _.._                     _.._                        _.._       ",
            "   _.-'    `-._            _.-'    `-._               _.-'    `-._    ",
            ".-'            `-..__..--'            `-..__..__..--'            `-. ",
        ]
        base = [
            "____________________________________________________________________",
            "\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\",
        ]
        by=max(7, gy-20)
        back_w=max(len(r) for r in back_massif)
        for tx in range(-6, mx, max(18, back_w-10)):
            for i,row in enumerate(back_massif):
                safe_addstr(stdscr, by+i, tx, row[:max(0,mx-tx-1)], C[1])
        # Hauptmassiv jetzt mehrfach über die ganze Breite
        my=max(9, gy-15)
        front_w=max(len(r) for r in massif)
        for tx in range(-4, mx, max(22, front_w-18)):
            for i,row in enumerate(massif):
                safe_addstr(stdscr, my+i, tx, row[:max(0,mx-tx-1)], C[7])
        # sanfte Hügelkette nach rechts/links anschließen
        fy=gy-4
        tile_w=max(len(r) for r in foothills)
        for tx in range(0, mx, tile_w-10):
            for i,row in enumerate(foothills):
                safe_addstr(stdscr, fy+i, tx, row[:max(0,mx-tx-1)], C[1])
        # ruhige Basislinie statt chaotischer Peaks
        by=gy-1
        for i,row in enumerate(base):
            tiled=(row * ((mx // max(1,len(row))) + 2))[:mx-1]
            safe_addstr(stdscr, by+i, 0, tiled, C[1])
    def _draw_cows(self,stdscr,C,tick):
        gy=self.ground_y
        cow_sprite=[
            "   ^__^ ",
            "   (oo)>",
            "  /|  | ",
            "   UU UU",
        ]
        cows=[
            (max(8,self.max_x//6), gy+1),
            (max(24,self.max_x//6+20), gy+2),
        ]
        for idx,(cx,cy) in enumerate(cows):
            bob = -1 if (tick//18 + idx) % 2 == 0 else 0
            for i,row in enumerate(cow_sprite):
                col=C[7] if i < 2 else C[1]
                safe_addstr(stdscr, cy+bob+i, cx, row, col)
            safe_addstr(stdscr, cy+bob+1, cx+4, 'oo', C[7]|curses.A_BOLD)
    def _draw_house(self,stdscr,C,tick):
        gy=self.ground_y; hx=self.house_x; hy=self.house_y; hw=len(HOUSE[0]); cx=hx+hw//2-len(CHIMNEY[0])//2; mx=self.max_x
        for i,line in enumerate(CHIMNEY): safe_addstr(stdscr,hy-2+i,cx,line,C[1])
        for s in range(3):
            sc=[".","o","O"," "][(tick//6+s)%4]; safe_addstr(stdscr,hy-4-s,cx+2,sc,C[7])
        for i,line in enumerate(HOUSE): safe_addstr(stdscr,hy+i,hx,line,C[3] if i<3 else C[1])
        lit=(tick//20)%3!=2; safe_addstr(stdscr,hy+5,hx+4,WINDOW_LIT if lit else WINDOW_DARK,C[3]|curses.A_BOLD if lit else C[1])
        for fx in self.fence_positions:
            safe_addstr(stdscr,gy+SPRITE_H,fx,FENCE_TOP,C[1]); safe_addstr(stdscr,gy+SPRITE_H+1,fx,FENCE_POST,C[1]); safe_addstr(stdscr,gy+SPRITE_H,fx+1,"-",C[1]); safe_addstr(stdscr,gy+SPRITE_H,fx+2,"-",C[1])
        for lx in self.lantern_positions:
            for i,line in enumerate(LANTERN): safe_addstr(stdscr,gy-len(LANTERN)+i+SPRITE_H,lx,line,C[3]|curses.A_BOLD if i==0 else C[1])
        for (sx,stype) in self.stones:
            sprite=STONES if stype==0 else STONE_SMALL
            for i,line in enumerate(sprite): safe_addstr(stdscr,gy+SPRITE_H-len(sprite)+i+1,sx,line,C[1])
        if self.bush_x<mx-10:
            for i,line in enumerate(BUSH): safe_addstr(stdscr,gy+SPRITE_H-len(BUSH)+i+1,self.bush_x,line,C[2])
    def _draw_water(self,stdscr,C,tick):
        gy=self.ground_y; mx=self.max_x
        lake_w=max(26,min(58,mx//3))
        lake_x=max(6,min(mx//5,mx-lake_w-8))
        lake_y=gy+1
        top = "_" + ("~" * max(8,lake_w-2)) + "_"
        mid = "\\" + ("." * max(8,lake_w-2)) + "/"
        low = " " + ("_" * max(8,lake_w-2)) + " "
        safe_addstr(stdscr,lake_y,lake_x,top[:max(0,mx-lake_x-1)],C[5]|curses.A_BOLD)
        safe_addstr(stdscr,lake_y+1,lake_x,mid[:max(0,mx-lake_x-1)],C[1])
        safe_addstr(stdscr,lake_y+2,lake_x,low[:max(0,mx-lake_x-1)],C[1])
        for rx in [lake_x+3,lake_x+6,lake_x+lake_w-7,lake_x+lake_w-4]:
            safe_addch(stdscr,lake_y-1,rx,'|',C[2])
            safe_addch(stdscr,lake_y-2,rx,'|',C[2])
            safe_addch(stdscr,lake_y-3,rx,'v',C[3])
        # kleiner Bach nach rechts
        brook_x=lake_x+lake_w-2
        for i in range(min(24,mx-brook_x-2)):
            yy=lake_y+1+(i//4)%2
            safe_addch(stdscr,yy,brook_x+i,'~' if (i+tick//4)%3 else '.',C[5])
    def _draw_forest(self,stdscr,C,tick):
        gy=self.ground_y
        for (tx,art) in self.trees:
            sprite=TREE_BIG if art==0 else (TREE_SMALL if art==1 else TREE_PINE); base_y=gy-len(sprite)
            for i,line in enumerate(sprite): safe_addstr(stdscr,base_y+i,tx,line,C[2]|curses.A_BOLD if i<len(sprite)-2 else C[3])
        for (gx,gt) in self.grass:
            off=1 if (gx+tick//20)%20==0 else 0; safe_addstr(stdscr,gy+SPRITE_H-1-off,gx,gt,C[2])
        for (fx,ftype,foff) in self.flowers:
            frame=FLOWERS[(tick//25+foff)%2]; col=C[4]|curses.A_BOLD if ftype%2==0 else C[6]|curses.A_BOLD
            for i,line in enumerate(frame): safe_addstr(stdscr,gy+SPRITE_H-3+i,fx,line,col)
    def _draw_air_deco(self,stdscr,C,tick):
        bx=int(self.balloon_x); by=int(self.balloon_y + math.sin(tick*0.04)*0.8)
        balloon=[
            "    .-^^-.    ",
            "  .-`----`-.  ",
            " /  _    _  | ",
            "|  (_)  (_)  |",
            "|     /\     |",
            "|    ----    |",
            "  `-.____.-`  ",
            "      ||      ",
            "      ||      ",
            "      []      ",
        ]
        for i,row in enumerate(balloon):
            safe_addstr(stdscr,by+i,bx,row,C[3] if i<7 else C[1])
        zx=int(self.zeppelin_x); zy=int(self.zeppelin_y + math.sin(tick*0.03)*0.5)
        zeppelin=[
            "        __---========---__        ",
            "    _--                  --_     ",
            "  .-                        -.   ",
            " /    ___            ___      |  ",
            "|___-`   `-.__  __.-`   `-___|   ",
            "|____________________________|   ",
            "              /_/  \_\          ",
        ]
        for i,row in enumerate(zeppelin):
            safe_addstr(stdscr,zy+i,zx,row,C[1])
    def _draw_sky(self,stdscr,C,tick):
        self._draw_illuminati_symbol(stdscr,C,tick); self._draw_air_deco(stdscr,C,tick); self._draw_moon(stdscr,C,tick); self._draw_sky_details(stdscr,C,tick)
        for c in self.clouds:
            for i,line in enumerate(CLOUDS[int(c[2])%len(CLOUDS)]): safe_addstr(stdscr,int(c[1])+i,int(c[0]),line,C[7]|curses.A_BOLD)
        for b in self.birds: safe_addstr(stdscr,int(b[1]),int(b[0]),BIRD_FRAMES[(tick//10)%2][0],C[5])
    def render(self,stdscr,C,tick):
        self._draw_sky(stdscr,C,tick); self._draw_cosmic_event(stdscr,C,tick); self._draw_mountains(stdscr,C,tick); self._draw_house(stdscr,C,tick); self._draw_water(stdscr,C,tick); self._draw_forest(stdscr,C,tick); self._draw_cows(stdscr,C,tick)
        gy=self.ground_y; mx=self.max_x
        for x in range(mx-1):
            wave="~" if (x+tick//4)%6==0 else "_"; safe_addch(stdscr,gy+SPRITE_H,x,wave,C[2]|curses.A_BOLD if (x+tick)%8<3 else C[2])
        for y in range(7,gy+SPRITE_H): safe_addch(stdscr,y,0,"|",C[2]); safe_addch(stdscr,y,mx-2,"|",C[2])
        safe_addstr(stdscr,7,0,"="*(mx-1),C[5])

class BlitzDashEffect:
    FOCUS_RING=["  ***  "," *   * ","*  O  *"," *   * ","  ***  "]
    SPEED_LINES=["------","=====","~~~~~","-----"]
    STRIKE_BURST=["\\|/","-X-","/|\\"]
    KANJI_LINES=["  ╔══╗  "," ║速║ "," ║攻║ ","  ╚══╝  "]
    SPEED_LABEL_FRAMES=[" >> BLITZ-DASH << "," >> BLITZ=DASH << "," >>-BLITZ-DASH-<< "," >>>BLITZDASH<<< "," >>=BLITZDASH=<< "]
    def __init__(self,x,y,facing,max_x,max_y,ground_y):
        self.start_x=float(x); self.start_y=float(y); self.px=float(x); self.py=float(y); self.facing=facing; self.max_x=max_x; self.max_y=max_y; self.ground_y=ground_y; self.phase=0; self.timer=0; self.done=False; self._phase_lens=[10,12,10,8]; self.particles=[]; self.afterimages=[]; self.strike_x=float(max_x-8) if facing=="right" else 8.0; self.shockwave=0.0; self.screen_flash=0
    def _update_focus(self):
        t=self.timer; cx=self.px+1; cy=self.py+1
        for i in range(6):
            a=t*0.5+i*math.pi/3; r=3+math.sin(t*0.3)*1.5
            self.particles.append(Particle(cx+r*math.cos(a)*2.2,cy+r*math.sin(a),random.choice(["*","+",".","o"]),5,0,0,5 if i%2==0 else 6))
        if t%2==0:
            for _ in range(4):
                sx=random.randint(0,self.max_x-1); sy=random.randint(8,self.ground_y)
                self.particles.append(Particle(sx,sy,"-",6,(cx-sx)*0.15,(cy-sy)*0.15,5))
    def _update_dash(self):
        t=self.timer; total=self._phase_lens[1]; progress=t/total; eased=math.sin(progress*math.pi*0.5) if progress<0.9 else 1.0
        self.px=(self.start_x+(self.strike_x-self.start_x)*eased if self.facing=="right" else self.start_x-(self.start_x-self.strike_x)*eased)
        if t%2==0: self.afterimages.append([int(self.px), int(self.py), max(0,8-t)])
        for _ in range(5):
            trail_x=self.px-(3 if self.facing=="right" else -3)*random.uniform(1,4)
            self.particles.append(Particle(trail_x,self.py+random.uniform(0,SPRITE_H),random.choice(["=","-","~",">"]),random.randint(3,7),-0.8 if self.facing=="right" else 0.8,random.uniform(-0.1,0.1),random.choice([4,5,6])))
        for _ in range(2): self.particles.append(Particle(self.px+random.uniform(0,3),self.ground_y+SPRITE_H,random.choice([".",",","*"]),6,random.uniform(-0.3,0.3),-0.4,7))
    def _update_strike(self):
        t=self.timer; cx=self.strike_x+1; cy=self.py+1; self.shockwave+=2.0
        for i in range(20):
            a=(i/20)*2*math.pi+t*0.2; r=self.shockwave*0.5
            self.particles.append(Particle(cx+r*math.cos(a)*2.0,cy+r*math.sin(a),random.choice(["*","#","!","X","*","#"]),random.randint(4,10),math.cos(a)*0.7,math.sin(a)*0.5,random.choice([3,4,5,6])))
        for _ in range(3): self.particles.append(Particle(cx+random.uniform(-3,3),cy-random.uniform(0,4),random.choice(["|","!","I"]),random.randint(5,12),random.uniform(-0.1,0.1),-0.6,4))
        self.screen_flash=max(0,6-t)
    def _update_slowdown(self):
        self.shockwave+=3.0; cx=self.strike_x+1; cy=self.py+1
        for i in range(8):
            a=(i/8)*2*math.pi; r=self.shockwave
            self.particles.append(Particle(cx+r*math.cos(a)*2.2,cy+r*math.sin(a),random.choice(["o","O","."]),random.randint(6,15),math.cos(a)*0.2,math.sin(a)*0.1,5))
    def update(self,ground_y):
        self.ground_y=ground_y; self.timer+=1; self.particles=[p for p in self.particles if p.update()]; self.afterimages=[[x,y,a-1] for x,y,a in self.afterimages if a>0]
        if self.phase==0: self._update_focus()
        elif self.phase==1: self._update_dash()
        elif self.phase==2: self._update_strike()
        elif self.phase==3: self._update_slowdown()
        if self.timer>=self._phase_lens[self.phase]: self.timer=0; self.phase+=1; self.done=self.phase>=4
    def render(self,stdscr,C,tick):
        cx=int(self.strike_x)+1; cy=int(self.py)+1
        if self.screen_flash>0:
            my,mx=stdscr.getmaxyx()
            for fy in range(8,my-2): safe_addstr(stdscr,fy,1," "*(mx-2),C[7]|curses.A_BOLD)
        for (ax,ay,alpha) in self.afterimages:
            attr=C[5] if alpha>4 else C[1]; gc=">" if self.facing=="right" else "<"
            for i in range(SPRITE_H): safe_addstr(stdscr,int(ay)+i,int(ax),gc*SPRITE_W,attr)
        for p in self.particles:
            attr=C.get(p.color_id,C[1]); attr|=curses.A_BOLD if p.life>p.max_life*0.7 else 0; safe_addch(stdscr,int(p.y),int(p.x),p.char,attr)
        for ax,ay,life in self.afterimages:
            col=(C[5] if life>3 else C[1])
            for i,row in enumerate([" o ","/|>","/ \\"]): safe_addstr(stdscr,ay+i,ax,row,col)
        if self.phase==0:
            ry=int(self.py)-2; rx=int(self.px)-3
            for i,line in enumerate(self.FOCUS_RING): safe_addstr(stdscr,ry+i,rx,line,C[6]|curses.A_BOLD)
            for i,line in enumerate(self.KANJI_LINES): safe_addstr(stdscr,10+i,3,line,C[5]|curses.A_BOLD if self.timer%4<2 else C[6]|curses.A_BOLD)
        if self.phase==1:
            my,mx=stdscr.getmaxyx(); label=self.SPEED_LABEL_FRAMES[int(self.timer)%len(self.SPEED_LABEL_FRAMES)]
            safe_addstr(stdscr,9,max(0,(mx-len(label))//2),label,C[4]|curses.A_BOLD)
            sl_y=int(self.py)+1; rng=range(0,int(self.px)) if self.facing=="right" else range(int(self.px)+SPRITE_W,int(mx-1))
            for sx in rng:
                ch=self.SPEED_LINES[(sx+self.timer)%len(self.SPEED_LINES)][0]; safe_addch(stdscr,sl_y,sx,ch,C[5]|curses.A_BOLD if sx%3==0 else C[4])
        if self.phase==2:
            for i,line in enumerate(self.STRIKE_BURST): safe_addstr(stdscr,cy-1+i,cx-1,line,C[4]|curses.A_BOLD)
            my,mx=stdscr.getmaxyx(); label="**  H I T !  **" if self.timer%2==0 else "**  K R A C H !  **"; safe_addstr(stdscr,9,max(0,(mx-len(label))//2),label,C[4]|curses.A_BOLD)
        if self.phase==3:
            r=int(self.shockwave)
            for i in range(48):
                a=(i/48)*2*math.pi; rx2=cx+int(r*math.cos(a)*2.2); ry2=cy+int(r*math.sin(a))
                if 8<=ry2<self.max_y-3 and 0<=rx2<self.max_x-1: safe_addch(stdscr,ry2,rx2,"O" if i%6==0 else "o",C[5]|curses.A_BOLD)
            my,mx=stdscr.getmaxyx(); safe_addstr(stdscr,9,max(0,(mx-32)//2),"... z e i t  g e f r o r e n ...",C[1])

class MegaMagicEffect:
    BEAM_CHARS=["=","~","-","━","═"]
    CIRCLE_CHARS=["*","o","O","0","@",".","+","x"]
    EXPLODE_CHARS=["*","#","@","X","!","#",".","*",".","o"]
    RUNE_LINES=[" ╔═══════════╗ "," ╔═╣ O * O ╠═╗ ","╔═╩═╝ ULTRA ╚═╩═╗","║   * MAGIE *   ║","╚═╦═╗ BLAST ╔═╦═╝"," ╚═╣ * O * ╠═╝ "," ╚═══════════╝ "]
    def __init__(self,x,y,facing,max_x,max_y):
        self.px=x; self.py=y; self.facing=facing; self.max_x=max_x; self.max_y=max_y; self.phase=0; self.timer=0; self.particles=[]; self.done=False; self._phase_lens=[30,40,35,20]; self.beam_reach=0; self.shockwave_r=0.0; self.rune_alpha=0
    def update(self):
        self.timer+=1; self.particles=[p for p in self.particles if p.update()]
        if self.phase==0: self._uc()
        elif self.phase==1: self._ub()
        elif self.phase==2: self._ue()
        elif self.phase==3: self._ua()
        if self.timer>=self._phase_lens[self.phase]: self.timer=0; self.phase+=1; self.done=self.phase>3
    def _uc(self):
        cx=self.px+1; cy=self.py+1; t=self.timer
        for i in range(4):
            a=t*0.4+i*math.pi/2; r=2+t*0.12
            self.particles.append(Particle(cx+r*math.cos(a)*2.2,cy+r*math.sin(a),random.choice(self.CIRCLE_CHARS),6,0,0,6 if i%2==0 else 5))
        if t>=15: self.rune_alpha=t-15
    def _ub(self):
        self.beam_reach=int((self.timer/self._phase_lens[1])*self.max_x); bx=self.px+3+self.beam_reach if self.facing=="right" else self.px-self.beam_reach; by=self.py+1
        for _ in range(5): self.particles.append(Particle(bx+random.uniform(-1,1),by+random.uniform(-1.5,1.5),random.choice(["*","#","!"]),random.randint(4,9),random.uniform(-0.3,0.3),random.uniform(-0.4,0.1),random.choice([3,4,5,6])))
    def _ue(self):
        self.shockwave_r+=1.8; cx=self.px+1; cy=self.py+1
        for i in range(16):
            a=(i/16)*2*math.pi+self.timer*0.1; r=self.shockwave_r
            self.particles.append(Particle(cx+r*math.cos(a)*2.2,cy+r*math.sin(a),random.choice(self.EXPLODE_CHARS),random.randint(3,8),math.cos(a)*0.5,math.sin(a)*0.3,random.choice([3,4,5,6])))
        for _ in range(6): self.particles.append(Particle(cx+random.uniform(-self.shockwave_r*.8,self.shockwave_r*.8),cy+random.uniform(-self.shockwave_r*.4,self.shockwave_r*.4),random.choice([".","*","*","o"]),random.randint(6,14),random.uniform(-0.4,0.4),random.uniform(-0.8,-0.1),random.choice([3,5,6])))
    def _ua(self):
        cx=self.px+1; cy=self.py+1
        for _ in range(3): self.particles.append(Particle(cx+random.uniform(-8,8),cy+random.uniform(-4,2),random.choice([".",".","o","*"]),random.randint(8,18),random.uniform(-0.15,0.15),random.uniform(-0.3,0.05),random.choice([3,4,6])))
    def render(self,stdscr,C,tick):
        for p in self.particles:
            attr=C.get(p.color_id,C[1]); attr|=curses.A_BOLD if p.life>p.max_life*0.6 else 0; safe_addch(stdscr,int(p.y),int(p.x),p.char,attr)
        if (self.phase==0 and self.rune_alpha>0) or self.phase==1:
            my,mx=stdscr.getmaxyx(); bw=max(len(l) for l in self.RUNE_LINES); bx=max(0,(mx-bw)//2); by=max(8,(my-len(self.RUNE_LINES))//2-2)
            for i,line in enumerate(self.RUNE_LINES): safe_addstr(stdscr,by+i,bx,line,(C[6] if i not in (0,len(self.RUNE_LINES)-1) else C[5])|curses.A_BOLD)
        if self.phase==1:
            by_row=self.py+1; rng=(range(self.px+3,min(self.px+3+self.beam_reach,self.max_x-1)) if self.facing=="right" else range(max(0,self.px-self.beam_reach),self.px))
            for bx in rng:
                ch=self.BEAM_CHARS[(bx+self.timer)%len(self.BEAM_CHARS)]
                safe_addch(stdscr,by_row,bx,ch,(C[4] if (bx+self.timer)%3==0 else C[5])|curses.A_BOLD)
                if random.random()<0.3: safe_addch(stdscr,by_row-1,bx,"~",C[6])
                if random.random()<0.3: safe_addch(stdscr,by_row+1,bx,"~",C[6])
        if self.phase==2:
            cx=self.px+1; cy=self.py+1; r=int(self.shockwave_r)
            for i in range(64):
                a=(i/64)*2*math.pi; rx=cx+int(r*math.cos(a)*2.2); ry=cy+int(r*math.sin(a))
                if 0<=rx<self.max_x-1 and 8<=ry<self.max_y-3: safe_addch(stdscr,ry,rx,"O" if i%8==0 else ("o" if i%4==0 else "."),C[4]|curses.A_BOLD)
        if self.phase>=2:
            my,mx=stdscr.getmaxyx(); label="* * U L T R A  M A G I E  B L A S T ! * *"; safe_addstr(stdscr,9,max(0,(mx-len(label))//2),label,(C[4] if tick%4<2 else C[6])|curses.A_BOLD)


class AtomicEffect:
    TITLE_FRAMES=[" I\'M  A T O M I C "," I M  A T O M I C "," I\'M * A T O M I C "," I\'M  A T O M I C "]
    FINAL_TEXT=[
        "╔══════════════════════════════════════════╗",
        "║         I   A M   A T O M I C            ║",
        "║     D I E   N A C H T   Z E R B R I C H T║",
        "╚══════════════════════════════════════════╝",
    ]
    def __init__(self,x,y,max_x,max_y,ground_y):
        self.px=float(x); self.py=float(y); self.base_y=float(y); self.max_x=max_x; self.max_y=max_y; self.ground_y=ground_y
        self.phase=0; self.timer=0; self.done=False; self.particles=[]; self.rings=[]; self.flash=0; self.blackout=False; self.radius=0.0
        self._phase_lens=[26,24,18,28,20]
    def _charge(self):
        cx=self.px+1; cy=self.py+1
        self.py=self.base_y-math.sin(self.timer*0.18)*0.6
        for i in range(10):
            a=(i/10)*2*math.pi+self.timer*0.07; r=3.0+self.timer*0.10
            self.particles.append(Particle(cx+r*math.cos(a)*2.2,cy+r*math.sin(a),random.choice([".","*","o","+","#"]),8,0,0,random.choice([5,6,7])))
        if self.timer%3==0:
            self.rings.append([cx,cy,2.0,6])
    def _silence(self):
        cx=self.px+1; cy=self.py+1
        for ring in self.rings:
            ring[2]+=0.9; ring[3]-=1
        self.rings=[r for r in self.rings if r[3]>0]
        for _ in range(8):
            self.particles.append(Particle(cx+random.uniform(-2,2),cy+random.uniform(-1,1),random.choice([".","·","*","o"]),10,random.uniform(-0.1,0.1),random.uniform(-0.2,0.1),7))
    def _invoke(self):
        cx=self.px+1; cy=self.py+1; self.flash=6
        if self.timer%2==0:
            self.rings.append([cx,cy,3.0+self.timer*0.7,8])
        for i in range(24):
            a=(i/24)*2*math.pi; r=4.0+self.timer*0.5
            self.particles.append(Particle(cx+r*math.cos(a)*2.4,cy+r*math.sin(a),random.choice(["*","#","O","@"]),9,math.cos(a)*0.2,math.sin(a)*0.1,random.choice([6,7])))
    def _detonate(self):
        cx=self.px+1; cy=self.py+1; self.radius+=3.2; self.flash=4
        for i in range(56):
            a=(i/56)*2*math.pi; r=self.radius
            self.particles.append(Particle(cx+r*math.cos(a)*2.4,cy+r*math.sin(a),random.choice(["*","#","@","O","X"]),12,math.cos(a)*0.65,math.sin(a)*0.35,random.choice([4,5,6,7])))
        for _ in range(18):
            self.particles.append(Particle(cx+random.uniform(-3,3),cy+random.uniform(-2,2),random.choice(["#","@","*","X"]),16,random.uniform(-1.0,1.0),random.uniform(-0.7,0.5),random.choice([4,5,6])))
    def _afterglow(self):
        self.blackout=True
        cx=self.px+1; cy=self.py+1
        for _ in range(8):
            self.particles.append(Particle(cx+random.uniform(-10,10),cy+random.uniform(-4,4),random.choice([".","o","*","+"]),20,random.uniform(-0.1,0.1),random.uniform(-0.05,0.05),7))
    def update(self,ground_y):
        self.ground_y=ground_y; self.timer+=1; self.particles=[p for p in self.particles if p.update()]
        if self.phase==0: self._charge()
        elif self.phase==1: self._silence()
        elif self.phase==2: self._invoke()
        elif self.phase==3: self._detonate()
        elif self.phase==4: self._afterglow()
        if self.flash>0: self.flash-=1
        if self.timer>=self._phase_lens[self.phase]:
            self.timer=0; self.phase+=1
            if self.phase>=5: self.done=True; self.blackout=False
    def render(self,stdscr,C,tick):
        my,mx=stdscr.getmaxyx(); cx=int(self.px)+1; cy=int(self.py)+1
        if self.blackout:
            for y in range(8,my-2):
                safe_addstr(stdscr,y,1," "*(mx-2),C[1])
            by=max(10,(my-len(self.FINAL_TEXT))//2); bx=max(0,(mx-len(self.FINAL_TEXT[0]))//2)
            for i,line in enumerate(self.FINAL_TEXT):
                safe_addstr(stdscr,by+i,bx,line,(C[7] if tick%2==0 else C[6])|curses.A_BOLD)
        if self.flash>0:
            for y in range(8,my-2,2):
                safe_addstr(stdscr,y,1," "*(mx-2),C[7]|curses.A_BOLD)
        for ring in self.rings:
            _,_,rr,_=ring
            for i in range(40):
                a=(i/40)*2*math.pi
                rx=cx+int(rr*math.cos(a)*2.3); ry=cy+int(rr*math.sin(a))
                if 8<=ry<my-2 and 0<=rx<mx-1:
                    safe_addch(stdscr,ry,rx,"O" if i%5==0 else "o",C[7]|curses.A_BOLD)
        for p in self.particles:
            attr=C.get(p.color_id,C[7])
            if p.life>p.max_life*0.65: attr|=curses.A_BOLD
            safe_addch(stdscr,int(p.y),int(p.x),p.char,attr)
        if self.phase in (0,1,2):
            label=self.TITLE_FRAMES[self.timer%len(self.TITLE_FRAMES)]
            safe_addstr(stdscr,9,max(0,(mx-len(label))//2),label,C[7]|curses.A_BOLD)
        if self.phase==2:
            whisper='"... I AM ATOMIC ..."'
            safe_addstr(stdscr,11,max(0,(mx-len(whisper))//2),whisper,C[6]|curses.A_BOLD)
        if self.phase==3:
            label="A T O M I C   D E T O N A T I O N"
            safe_addstr(stdscr,9,max(0,(mx-len(label))//2),label,C[7]|curses.A_BOLD)

class OmegaBurstEffect:
    OMEGA_TITLE_FRAMES=[" .. OMEGA BURST .. "," ## OMEGA BURST ## "," ▓▓ OMEGA BURST ▓▓ "," ██ OMEGA BURST ██ "," ▓▓ OMEGA BURST ▓▓ "," ## OMEGA BURST ## "]
    PILLAR_CHARS=["|","║","│","I","!","|"]
    BEAM_CHARS=["|","!","║","I","│"]
    NOVA_CHARS=["*","#","@","*","#",".","X","O"]
    AURA_FRAMES=[["  ╔══════╗  "," ╔╝ *  * ╚╗ ","╔╝  *  *  ╚╗","║  *  O  * ║","╚╗  *  *  ╔╝"," ╚╗ *  * ╔╝ ","  ╚══════╝  "],["  ╔══════╗  "," ╔╝ ** * ╚╗ ","╔╝  * ** ╚╗ ","║ *  O  ** ║","╚╗ ** *   ╔╝"," ╚╗ * ** ╔╝ ","  ╚══════╝  "],["  ╔══════╗  "," ╔╝* *  *╚╗ ","╔╝ **    *╚╗","║**  O   **║","╚╗*    ** ╔╝"," ╚╗*  * * ╔╝","  ╚══════╝  "]]
    FINAL_TEXT=["╔══════════════════════════════════════╗","║  *  O M E G A   B U R S T  *        ║","║     D I E   W E L T   B E B T !      ║","╚══════════════════════════════════════╝"]
    def __init__(self,x,y,facing,max_x,max_y,ground_y):
        self.px=float(x); self.py=float(y); self.origin_y=float(y); self.facing=facing; self.max_x=max_x; self.max_y=max_y; self.ground_y=ground_y; self.phase=0; self.timer=0; self.done=False; self._phase_lens=[15,20,18,15,20,12]; self.particles=[]; self.pillars=[]; self.afterimages=[]; self.nova_r=0.0; self.shake_x=0; self.shake_y=0; self.blackout=False
    def _update_rise(self):
        t=self.timer; self.py=self.origin_y-t*0.4
        for _ in range(6):
            sx=random.randint(2,self.max_x-3)
            self.particles.append(Particle(sx,self.ground_y+SPRITE_H,random.choice([".","o","*","+"]),random.randint(8,16),dx=random.uniform(-0.1,0.1),dy=-0.5,color_id=random.choice([5,6,3])))
        cx=self.px+1; cy=self.py+1
        for i in range(8):
            a=(i/8)*2*math.pi; r=2+t*0.3
            self.particles.append(Particle(cx+r*math.cos(a)*2.2,cy+r*math.sin(a),random.choice(["o","*","+"]),4,0,0,color_id=6 if i%2==0 else 5))
    def _update_aura(self):
        t=self.timer; cx=self.px+1; cy=self.py+1
        for i in range(12):
            a=(i/12)*2*math.pi+t*0.1; r=5+math.sin(t*0.4)*2
            self.particles.append(Particle(cx+r*math.cos(a)*2.5,cy+r*math.sin(a),random.choice(["*","#","*","#"]),random.randint(5,10),math.cos(a)*0.3,math.sin(a)*0.2,color_id=random.choice([3,4,5,6])))
        self.shake_x=random.randint(-1,1) if t%3==0 else 0; self.shake_y=random.randint(-1,0) if t%4==0 else 0
        if t%3==0: self.pillars.append([random.randint(5,self.max_x-6),1,random.choice([4,5,6])])
    def _update_beam_down(self):
        cx=int(self.px)+1
        for bx_off in range(-2,3):
            bx=cx+bx_off
            for by in range(8,self.ground_y+SPRITE_H):
                if random.random()<0.7:
                    self.particles.append(Particle(bx+random.uniform(-0.5,0.5),float(by),random.choice(self.BEAM_CHARS),random.randint(2,5),dx=random.uniform(-0.2,0.2),dy=0.0,color_id=random.choice([3,4,5])))
        if self.timer%2==0:
            for _ in range(3): self.pillars.append([random.randint(5,self.max_x-6),1,random.choice([4,5,6,3])])
        self.shake_x=random.randint(-2,2); self.shake_y=random.randint(-1,1)
    def _update_pillars(self):
        for p in self.pillars: p[1]=min(p[1]+2,self.ground_y-8)
        if self.timer%2==0:
            for _ in range(2): self.pillars.append([random.randint(3,self.max_x-4),1,random.choice([4,5,6])])
        for pillar in self.pillars:
            px2=pillar[0]; top_y=self.ground_y+SPRITE_H-pillar[1]
            for _ in range(2): self.particles.append(Particle(px2+random.uniform(-1,1),float(top_y),random.choice(["*","*","#"]),random.randint(6,12),dx=random.uniform(-0.3,0.3),dy=-0.4,color_id=pillar[2]))
        self.shake_x=random.randint(-1,1); self.shake_y=0
    def _update_nova(self):
        self.nova_r+=3.5; cx=self.px+1; cy=self.py+1
        for i in range(32):
            a=(i/32)*2*math.pi; r=self.nova_r; nx=cx+r*math.cos(a)*2.2; ny=cy+r*math.sin(a)
            if 0<=nx<self.max_x and 8<=ny<self.max_y-3: self.particles.append(Particle(nx,ny,random.choice(self.NOVA_CHARS),random.randint(8,18),math.cos(a)*0.5,math.sin(a)*0.3,color_id=random.choice([3,4,5,6])))
        for _ in range(8): self.particles.append(Particle(cx+random.uniform(-3,3),cy+random.uniform(-2,2),random.choice(["*","#","X","#"]),random.randint(10,20),dx=random.uniform(-1.0,1.0),dy=random.uniform(-0.8,0.4),color_id=random.choice([3,4,6])))
        self.shake_x=random.randint(-2,2); self.shake_y=random.randint(-1,1)
    def _update_blackout(self): self.blackout=True; self.shake_x=0; self.shake_y=0
    def update(self,ground_y):
        self.ground_y=ground_y; self.timer+=1; self.particles=[p for p in self.particles if p.update()]
        if self.phase==0: self._update_rise()
        elif self.phase==1: self._update_aura()
        elif self.phase==2: self._update_beam_down()
        elif self.phase==3: self._update_pillars()
        elif self.phase==4: self._update_nova()
        elif self.phase==5: self._update_blackout()
        if self.timer>=self._phase_lens[self.phase]: self.timer=0; self.phase+=1
        if self.phase==3: self.pillars=[]
        if self.phase>=6: self.done=True; self.blackout=False
    def render(self,stdscr,C,tick):
        my,mx=stdscr.getmaxyx(); sx=self.shake_x; sy=self.shake_y; cx=int(self.px)+1+sx; cy=int(self.py)+1+sy
        if self.blackout:
            stdscr.erase(); by=max(9,(my-len(self.FINAL_TEXT))//2); bx=max(0,(mx-len(self.FINAL_TEXT[0]))//2)
            for i,line in enumerate(self.FINAL_TEXT): safe_addstr(stdscr,by+i,bx,line,(C[4] if i in (0,3) else C[3])|curses.A_BOLD if self.timer%2==0 else C[6]|curses.A_BOLD); return
        for ax,ay,life in self.afterimages:
            col=(C[5] if life>3 else C[1])
            for i,row in enumerate([" o ","/|>","/ \\"]): safe_addstr(stdscr,ay+i,ax,row,col)
        if self.phase==0:
            ring_r=int(2+self.timer*0.5)
            for i in range(24):
                a=(i/24)*2*math.pi; rx2=cx+int(ring_r*math.cos(a)*2.2); ry2=cy+int(ring_r*math.sin(a))
                if 8<=ry2<my-3 and 0<=rx2<mx-1: safe_addch(stdscr,ry2,rx2,"O" if i%4==0 else "o",C[6]|curses.A_BOLD)
            safe_addstr(stdscr,9,max(0,(mx-27)//2),"  ~ OMEGA ENERGIE LAEDT ~  ",C[5]|curses.A_BOLD)
        if self.phase==1:
            aura=self.AURA_FRAMES[self.timer%len(self.AURA_FRAMES)]; ay=cy-len(aura)//2
            for i,line in enumerate(aura): safe_addstr(stdscr,ay+i+sy,max(0,cx-len(line)//2+sx),line,C[6]|curses.A_BOLD if self.timer%2==0 else C[5]|curses.A_BOLD)
            safe_addstr(stdscr,9,max(0,(mx-24)//2),self.OMEGA_TITLE_FRAMES[self.timer%len(self.OMEGA_TITLE_FRAMES)],C[6]|curses.A_BOLD)
        if self.phase==2:
            for bx_off in range(-1,2):
                bx2=cx+bx_off
                for by2 in range(8,self.ground_y+SPRITE_H,2): safe_addch(stdscr,by2,bx2,self.BEAM_CHARS[(by2+self.timer)%len(self.BEAM_CHARS)],C[4]|curses.A_BOLD if (by2+self.timer)%3==0 else C[3])
            safe_addstr(stdscr,9,max(0,(mx-24)//2),self.OMEGA_TITLE_FRAMES[self.timer%len(self.OMEGA_TITLE_FRAMES)],C[4]|curses.A_BOLD)
        for pillar in self.pillars:
            px2=pillar[0]+sx; h=pillar[1]; col=C[pillar[2]]|curses.A_BOLD
            for py2 in range(self.ground_y+SPRITE_H-h,self.ground_y+SPRITE_H+1): safe_addch(stdscr,py2,px2,self.PILLAR_CHARS[(py2+self.timer)%len(self.PILLAR_CHARS)],col)
        if self.phase==4:
            r=int(self.nova_r)
            for i in range(64):
                a=(i/64)*2*math.pi; rx2=cx+int(r*math.cos(a)*2.2); ry2=cy+int(r*math.sin(a))
                if 8<=ry2<my-3 and 0<=rx2<mx-1: safe_addch(stdscr,ry2,rx2,"*" if i%8==0 else ("O" if i%4==0 else "o"),C[4]|curses.A_BOLD if i%2==0 else C[6]|curses.A_BOLD)
            safe_addstr(stdscr,9,max(0,(mx-24)//2),self.OMEGA_TITLE_FRAMES[self.timer%len(self.OMEGA_TITLE_FRAMES)],C[3]|curses.A_BOLD if self.timer%2==0 else C[4]|curses.A_BOLD)
        for p in self.particles:
            attr=C.get(p.color_id,C[1]); attr|=curses.A_BOLD if p.life>p.max_life*0.6 else 0; safe_addch(stdscr,int(p.y)+sy,int(p.x)+sx,p.char,attr)


class ShieldEffect:
    SIGIL_FRAMES=[
        ["   .-====-.   ","  /  ****  \\  "," |  **[]**  | "," |  **[]**  | ","  \\  ****  /  ","   `-====-'   "],
        ["   .-####-.   ","  /  ####  \\  "," |  ##[]##  | "," |  ##[]##  | ","  \\  ####  /  ","   `-####-'   "],
        ["   .-OOOO-.   ","  /  OOOO  \\  "," |  OO[]OO  | "," |  OO[]OO  | ","  \\  OOOO  /  ","   `-OOOO-'   "],
    ]
    def __init__(self, x, y):
        self.x=float(x); self.y=float(y); self.timer=0; self.done=False; self.particles=[]; self.land_impact=0
    def update(self, px, py):
        self.x=float(px); self.y=float(py); self.timer+=1
        self.particles=[p for p in self.particles if p.update()]
        if self.land_impact>0: self.land_impact-=1
        cx=self.x+1; cy=self.y+1
        for i in range(6):
            a=(i/6)*2*math.pi + self.timer*0.12
            r=4.2
            self.particles.append(Particle(cx+r*math.cos(a)*2.0, cy+r*math.sin(a), random.choice(['.','*','o']), 6, 0, 0, random.choice([5,6,7])))
        if self.timer>10:
            for _ in range(4):
                self.particles.append(Particle(cx+random.uniform(1.5,4.5), cy+random.uniform(-2,2), random.choice(['|','!','/','\\']), 5, random.uniform(0.1,0.5), random.uniform(-0.1,0.1), 7))
        if self.timer>=18:
            self.done=True
    def render(self, stdscr, C, tick):
        frame=self.SIGIL_FRAMES[(self.timer//2)%len(self.SIGIL_FRAMES)]
        sx=int(self.x)-5; sy=int(self.y)-1
        for i,row in enumerate(frame):
            safe_addstr(stdscr, sy+i, sx, row, (C[7] if tick%4<2 else C[5])|curses.A_BOLD)
        # front barrier wall
        bx=int(self.x)+3; top=int(self.y)-1
        for yy in range(top, top+6):
            safe_addch(stdscr, yy, bx, '|', C[7]|curses.A_BOLD)
            if self.timer>4: safe_addch(stdscr, yy, bx+1, ']', C[5]|curses.A_BOLD)
        for p in self.particles:
            attr=C.get(p.color_id,C[7])
            if p.life>p.max_life*0.6: attr|=curses.A_BOLD
            safe_addch(stdscr,int(p.y),int(p.x),p.char,attr)
        if self.timer > 6:
            safe_addstr(stdscr, sy-1, max(0,sx-3), "<< SIGIL WALL >>", C[6]|curses.A_BOLD)

class Stickman:
    def __init__(self,x,y):
        self.x=float(x); self.y=float(y); self.vy=0.0; self.on_ground=True; self.was_on_ground=True; self.facing="right"; self.state="idle"; self.frame=0; self.frame_timer=0; self.frame_speed=8; self.dead=False; self.attack_timer=0; self.defend_timer=0; self.particles=[]; self.jump_count=0; self.land_flash=0; self.mega_timer=0
    def update(self,keys,ground_y,max_x,locked=False):
        self.was_on_ground=self.on_ground; self.particles=[p for p in self.particles if p.update()]
        if self.dead: self._advance_frame(); return
        moving=False
        if self.mega_timer==0 and not locked:
            if "LEFT" in keys: self.x-=MOVE_SPEED; self.facing="left"; moving=True
            if "RIGHT" in keys: self.x+=MOVE_SPEED; self.facing="right"; moving=True
        if "JUMP" in keys and not locked:
            if self.on_ground: self.vy=JUMP_FORCE; self.on_ground=False; self.jump_count=1; self._spawn_dust()
            elif self.jump_count==1: self.vy=JUMP_FORCE*0.85; self.jump_count=2
        if "ATTACK" in keys and self.attack_timer==0 and not locked: self.attack_timer=20
        if "DEFEND" in keys and not locked: self.defend_timer=8
        if "MEGA" in keys and self.mega_timer==0 and not locked: self.mega_timer=70
        self.x=max(1.0,min(self.x,float(max_x-SPRITE_W-2)))
        if not self.on_ground: self.vy+=GRAVITY; self.y+=self.vy
        if self.y>=ground_y:
            if not self.was_on_ground: self.land_flash=4; self._spawn_dust()
            self.y=float(ground_y); self.vy=0.0; self.on_ground=True; self.jump_count=0
        else: self.on_ground=False
        if self.attack_timer>0: self.attack_timer-=1
        if self.defend_timer>0: self.defend_timer-=1
        if self.land_flash>0: self.land_flash-=1
        if self.mega_timer>0: self.mega_timer-=1
        self._update_state(moving,locked); self._advance_frame()
    def sync_dash(self,dash):
        if dash.phase==1: self.x=dash.px; self.y=dash.py
        elif dash.phase==2: self.x=dash.strike_x; self.y=dash.start_y
        self.state={0:"dash_prep",1:"dash_run",2:"dash_strike",3:"dash_end"}.get(dash.phase,"idle")
    def sync_omega(self,omega):
        self.y=omega.py if omega.phase<=2 else omega.origin_y
        self.state={0:"omega_charge",1:"omega_charge",2:"omega_fire",3:"omega_fire",4:"omega_fire",5:"omega_end"}.get(omega.phase,"idle")
    def _spawn_dust(self):
        for i in range(3): self.particles.append(Particle(self.x+1,self.y+SPRITE_H,".",6,dx=(i-1)*0.4,dy=-0.2))
    def _update_state(self,moving,locked=False):
        if locked: return
        if self.mega_timer>40: self.state="charge"
        elif self.mega_timer>0: self.state="mega_fire"
        elif self.attack_timer>12: self.state="attack_right" if self.facing=="right" else "attack_left"
        elif self.defend_timer>0: self.state="defend"
        elif not self.on_ground: self.state="jump" if self.vy<0 else "fall"
        elif moving: self.state="walk_right" if self.facing=="right" else "walk_left"
        else: self.state="idle"
    def _advance_frame(self):
        self.frame_timer+=1; frames=SPRITES.get(self.state,SPRITES["idle"]); speed=3 if ("dash" in self.state or "omega" in self.state) else (4 if self.mega_timer>0 else self.frame_speed)
        if self.frame_timer>=speed:
            self.frame_timer=0; self.frame=(min(self.frame+1,len(frames)-1) if self.state=="die" else (self.frame+1)%len(frames))
    def get_sprite(self): return SPRITES.get(self.state,SPRITES["idle"])[min(self.frame,len(SPRITES.get(self.state,SPRITES["idle"]))-1)]
    def trigger_death(self):
        if not self.dead: self.dead=True; self.state="die"; self.frame=0; self.frame_speed=16

def safe_addstr(stdscr,y,x,text,attr=0):
    my,mx=stdscr.getmaxyx()
    if y<0 or y>=my-1: return
    if x<0: text=text[-x:]; x=0
    if x>=mx: return
    text=text[:max(0,mx-x-1)]
    if not text: return
    try: stdscr.addstr(y,x,text,attr)
    except curses.error: pass

def safe_addch(stdscr,y,x,ch,attr=0):
    my,mx=stdscr.getmaxyx()
    if 0<=y<my-1 and 0<=x<mx-1:
        try: stdscr.addch(y,x,ch,attr)
        except curses.error: pass

def resize_terminal(cols=160, rows=45):
    if sys.platform=="win32":
        try: os.system(f"mode con: cols={cols} lines={rows}")
        except Exception: pass
    else:
        try: sys.stdout.write(f"\033[8;{rows};{cols}t"); sys.stdout.flush()
        except Exception: pass
    time.sleep(0.3)

LEFT="LEFT"; RIGHT="RIGHT"; JUMP="JUMP"; ATTACK="ATTACK"; DEFEND="DEFEND"; MEGA="MEGA"; DASH="DASH"; OMEGA="OMEGA"; ATOMIC="ATOMIC"

def main(stdscr):
    curses.curs_set(0); stdscr.nodelay(True); curses.start_color()
    try: curses.use_default_colors(); bg=-1
    except: bg=curses.COLOR_BLACK
    curses.init_pair(1,curses.COLOR_WHITE,bg); curses.init_pair(2,curses.COLOR_GREEN,bg); curses.init_pair(3,curses.COLOR_YELLOW,bg); curses.init_pair(4,curses.COLOR_RED,bg); curses.init_pair(5,curses.COLOR_CYAN,bg); curses.init_pair(6,curses.COLOR_MAGENTA,bg); curses.init_pair(7,curses.COLOR_WHITE,bg)
    C={i:curses.color_pair(i) for i in range(1,8)}
    max_y,max_x=stdscr.getmaxyx(); ground_y=max_y-SPRITE_H-3
    player=Stickman(max_x//2,ground_y); world=World(max_x,max_y,ground_y)
    mega_effect=None; dash_effect=None; omega_effect=None; atomic_effect=None; shield_effect=None
    messages=["Willkommen!  X=Blitz-Dash  M=Ultra Magie  Z=Omega Burst  C=Atomic  R=Reset  Q=Ende"]
    TARGET_FPS=30; frame_time=1.0/TARGET_FPS; last_time=time.time(); tick=0
    while True:
        now=time.time()
        if now-last_time<frame_time:
            time.sleep(max(0.001,frame_time-(now-last_time))); continue
        last_time=now; tick+=1
        keys=set()
        while True:
            ch=stdscr.getch()
            if ch==-1: break
            if ch in (ord("q"),ord("Q"),27): return
            if ch==curses.KEY_LEFT: keys.add(LEFT)
            if ch==curses.KEY_RIGHT: keys.add(RIGHT)
            if ch in (curses.KEY_UP,ord(" ")): keys.add(JUMP)
            if ch in (ord("a"),ord("A")): keys.add(ATTACK)
            if ch in (ord("d"),ord("D")): keys.add(DEFEND)
            if ch in (ord("m"),ord("M")): keys.add(MEGA)
            if ch in (ord("x"),ord("X")): keys.add(DASH)
            if ch in (ord("z"),ord("Z")): keys.add(OMEGA)
            if ch in (ord("c"),ord("C")): keys.add(ATOMIC)
            if ch in (ord("k"),ord("K")):
                player.trigger_death(); messages.append("Strickmaennchen ist tot!"); messages=messages[-4:]
            if ch in (ord("r"),ord("R")):
                max_y,max_x=stdscr.getmaxyx(); ground_y=max_y-SPRITE_H-3; player=Stickman(max_x//2,ground_y); world=World(max_x,max_y,ground_y); mega_effect=None; dash_effect=None; omega_effect=None; atomic_effect=None; shield_effect=None; messages.append("Respawn + neue Welt!"); messages=messages[-4:]
        max_y,max_x=stdscr.getmaxyx(); ground_y=max_y-SPRITE_H-3
        any_special=(dash_effect is not None or omega_effect is not None or atomic_effect is not None)
        if DASH in keys and dash_effect is None and omega_effect is None and not player.dead and mega_effect is None:
            dash_effect=BlitzDashEffect(int(player.x),int(player.y),player.facing,max_x,max_y,ground_y); messages.append("BLITZ-DASH ATTACKE!"); messages=messages[-4:]
        if OMEGA in keys and omega_effect is None and dash_effect is None and atomic_effect is None and not player.dead and mega_effect is None:
            omega_effect=OmegaBurstEffect(int(player.x),int(player.y),player.facing,max_x,max_y,ground_y); messages.append("OMEGA BURST!"); messages=messages[-4:]
        if ATOMIC in keys and atomic_effect is None and dash_effect is None and omega_effect is None and not player.dead and mega_effect is None:
            atomic_effect=AtomicEffect(int(player.x),int(player.y),max_x,max_y,ground_y); messages.append("I AM ATOMIC!"); messages=messages[-4:]
        if DEFEND in keys and shield_effect is None and not player.dead:
            shield_effect=ShieldEffect(int(player.x),int(player.y))
        if dash_effect:
            dash_effect.update(ground_y); player.sync_dash(dash_effect)
            if dash_effect.done: dash_effect=None; player.state="idle"
        if omega_effect:
            omega_effect.update(ground_y); player.sync_omega(omega_effect)
            if omega_effect.done: omega_effect=None; player.state="idle"; player.y=float(ground_y)
        if atomic_effect:
            atomic_effect.update(ground_y); player.state="omega_charge" if atomic_effect.phase<2 else ("omega_fire" if atomic_effect.phase<4 else "omega_end")
            player.y=atomic_effect.py if atomic_effect.phase<3 else float(ground_y)
            if atomic_effect.done: atomic_effect=None; player.state="idle"; player.y=float(ground_y)
        if shield_effect:
            shield_effect.update(player.x, player.y)
            if shield_effect.done: shield_effect=None
        if not any_special: player.update(keys,ground_y,max_x,locked=False)
        world.update(tick,max_x,max_y,ground_y)
        if MEGA in keys and mega_effect is None and not player.dead and not any_special:
            mega_effect=MegaMagicEffect(int(player.x),int(player.y),player.facing,max_x,max_y); messages.append("ULTRA MAGIE ANIME ATTACKE!"); messages=messages[-4:]
        if mega_effect:
            mega_effect.px=int(player.x); mega_effect.py=int(player.y); mega_effect.update()
            if mega_effect.done: mega_effect=None
        stdscr.erase()
        if omega_effect and omega_effect.blackout:
            omega_effect.render(stdscr,C,tick)
        elif atomic_effect and atomic_effect.blackout:
            atomic_effect.render(stdscr,C,tick)
        else:
            world.render(stdscr,C,tick)
            for p in player.particles: safe_addch(stdscr,int(p.y),int(p.x),p.char,C[6])
            if mega_effect: mega_effect.render(stdscr,C,tick)
            if dash_effect: dash_effect.render(stdscr,C,tick)
            if omega_effect: omega_effect.render(stdscr,C,tick)
            if atomic_effect: atomic_effect.render(stdscr,C,tick)
            if shield_effect: shield_effect.render(stdscr,C,tick)
            sprite=player.get_sprite(); px,py=int(player.x),int(player.y)
            if omega_effect: px+=omega_effect.shake_x; py+=omega_effect.shake_y
            if player.dead: color=C[7]
            elif atomic_effect and atomic_effect.phase>=2: color=C[7]|curses.A_BOLD
            elif atomic_effect: color=C[6]|curses.A_BOLD
            elif omega_effect and omega_effect.phase in (2,3,4): color=C[6]|curses.A_BOLD
            elif omega_effect: color=C[5]|curses.A_BOLD
            elif dash_effect and dash_effect.phase==1: color=C[5]|curses.A_BOLD
            elif dash_effect and dash_effect.phase==2: color=C[4]|curses.A_BOLD
            elif player.mega_timer>40: color=(C[5] if tick%4<2 else C[6])|curses.A_BOLD
            elif player.mega_timer>0: color=C[4]|curses.A_BOLD
            elif "attack" in player.state: color=C[4]|curses.A_BOLD
            elif player.land_flash>0: color=C[5]|curses.A_BOLD
            else: color=C[3]
            for i,row in enumerate(sprite): safe_addstr(stdscr,py+i,px,row,color)
            if player.on_ground and not player.dead: safe_addstr(stdscr,ground_y+SPRITE_H+1,px," ~ ",C[2])
            if player.mega_timer>40:
                pct=(70-player.mega_timer)/30.0; bw=20; filled=int(pct*bw); bar="["+"X"*filled+"."*(bw-filled)+"]"
                safe_addstr(stdscr,py-2,max(1,px-8),f" MAGIE LAEDT {int(pct*100)}% ",C[6]|curses.A_BOLD)
                safe_addstr(stdscr,py-1,max(1,px-8),bar,C[5]|curses.A_BOLD)
        title="[ ASCII ENGINE v3.2 -- LEBENDIGE WELT + BLITZ-DASH + OMEGA + ATOMIC ]"; ctrl="<- ->=Laufen | SPACE=Springen | A=Angriff | D=Block | M=MAGIE | X=BLITZ-DASH | Z=OMEGA BURST | C=ATOMIC | K=Tod | R=Reset | Q=Ende"
        safe_addstr(stdscr,0,max(0,(max_x-len(title))//2),title,C[5]|curses.A_BOLD)
        safe_addstr(stdscr,1,max(0,(max_x-len(ctrl))//2),ctrl[:max_x-1],C[1]); safe_addstr(stdscr,2,0,"="*(max_x-1),C[5])
        for i,msg in enumerate(messages[-2:]): safe_addstr(stdscr,3+i,2,f"> {msg}"[:max_x-3],C[5])
        info=(f" Pos:({int(player.x):3d},{int(player.y):3d}) State:{player.state:<16} VY:{player.vy:+.1f} {'BODEN' if player.on_ground else 'LUFT '} Mega:{player.mega_timer:2d} Tick:{tick}")
        safe_addstr(stdscr,max_y-2,0,"-"*(max_x-1),C[5]); safe_addstr(stdscr,max_y-1,0,info[:max_x-1],C[1]); stdscr.refresh()

if __name__=="__main__":
    print("="*62)
    print(" ASCII Strickmaennchen Engine v3.1")
    print(" Lebendige Welt + Ultra Magie + Blitz-Dash + OMEGA BURST + ATOMIC")
    print("="*62)
    print(f" Python {sys.version.split()[0]}")
    print()
    print(" Steuerung:")
    print(" <- -> Laufen")
    print(" SPACE/UP Springen (2x = Doppelsprung)")
    print(" A Angriff")
    print(" D Verteidigung / Block")
    print(" M ULTRA MAGIE ANIME ATTACKE")
    print(" X BLITZ-DASH ATTACKE")
    print(" Z OMEGA BURST")
    print(" C I AM ATOMIC")
    print(" K Tod-Animation")
    print(" R Respawn + neue Welt")
    print(" Q / ESC Beenden")
    print()
    print(" Passe Terminal-Groesse an (160x45 = ca. 1280x720)...")
    resize_terminal(160,45)
    print(" Starte...")
    time.sleep(0.5)
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"\nFehler: {e}")
        print("Tipp: Terminal mind. 80x24 Zeichen gross machen.")
        print("      Windows: pip install windows-curses")
    print("\nEngine beendet. Tschuess!")
