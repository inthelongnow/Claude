"""Add TrimBox/BleedBox to the print PDF and build a tiled print-at-home version."""
import sys
import pymupdf as fitz
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject

src, out_print, out_tiles = sys.argv[1], sys.argv[2], sys.argv[3]
PT = 72.0
BLEED = 0.125 * PT

# ---- 1. printer boxes
r = PdfReader(src)
w = PdfWriter()
for p in r.pages:
    W, H = float(p.mediabox.width), float(p.mediabox.height)
    p.trimbox = RectangleObject([BLEED, BLEED, W - BLEED, H - BLEED])
    p.bleedbox = RectangleObject([0, 0, W, H])
    p.artbox = RectangleObject([BLEED, BLEED, W - BLEED, H - BLEED])
    w.add_page(p)
w.add_metadata({'/Title': 'Cayman Quest - game board (27 x 18 in, 0.125 in bleed)', '/Creator': 'Cayman Quest board generator'})
with open(out_print, 'wb') as fh:
    w.write(fh)

# ---- 2. tiled print-at-home (US Letter landscape, 100% scale, overlapping tiles)
board = fitz.open(src)
bp = board[0]
TW, TH = 27 * PT, 18 * PT                     # trim size
ox, oy = BLEED, BLEED                         # trim origin inside the bleed page
PW, PH = 11 * PT, 8.5 * PT
M = 0.45 * PT                                 # page margin (most printers can't print to the edge)
OV = 0.35 * PT                                # overlap between neighbouring tiles
cw, ch = PW - 2 * M, PH - 2 * M - 0.25 * PT   # printable tile size (leave room for a caption)
cols = int(-(-(TW - OV) // (cw - OV)))
rows = int(-(-(TH - OV) // (ch - OV)))
stepx = (TW - cw) / (cols - 1)
stepy = (TH - ch) / (rows - 1)
doc = fitz.open()
letters = 'ABCDEFGH'
# cover/assembly page
cov = doc.new_page(width=PW, height=PH)
cov.insert_text((M, M + 18), 'Cayman Quest board - print-at-home tiles', fontsize=18, fontname='helv')
cov.insert_text((M, M + 42), f'{rows} rows x {cols} columns = {rows*cols} Letter pages, landscape, print at 100% / "Actual size" (do not scale to fit).',
                fontsize=10, fontname='helv')
cov.insert_text((M, M + 58), 'Trim each page along the thin grey line on its right and bottom edges, overlap onto the next tile, line up the art and tape.',
                fontsize=10, fontname='helv')
cov.insert_text((M, M + 74), 'Glue the assembled sheet onto foam board or card for a quick playtest board (27 x 18 in).',
                fontsize=10, fontname='helv')
# assembly diagram
dw = PW - 2 * M
scale = dw / TW
gx, gy = M, M + 100
thumb = fitz.Rect(gx, gy, gx + TW * scale, gy + TH * scale)
cov.show_pdf_page(thumb, board, 0, clip=fitz.Rect(ox, oy, ox + TW, oy + TH))
for rr in range(rows):
    for cc in range(cols):
        x0 = cc * stepx; y0 = rr * stepy
        rect = fitz.Rect(gx + x0 * scale, gy + y0 * scale, gx + (x0 + cw) * scale, gy + (y0 + ch) * scale)
        cov.draw_rect(rect, color=(1, 1, 1), width=1.2)
        cov.insert_text((rect.x0 + 6, rect.y0 + 16), f'{letters[rr]}{cc+1}', fontsize=13, fontname='hebo', color=(1, 1, 1))
for rr in range(rows):
    for cc in range(cols):
        x0 = cc * stepx; y0 = rr * stepy
        pg = doc.new_page(width=PW, height=PH)
        target = fitz.Rect(M, M, M + cw, M + ch)
        pg.show_pdf_page(target, board, 0, clip=fitz.Rect(ox + x0, oy + y0, ox + x0 + cw, oy + y0 + ch))
        pg.draw_rect(target, color=(0.55, 0.55, 0.55), width=0.5)
        # shade the overlap strips that the next tile covers
        if cc < cols - 1:
            ovx = (x0 + cw) - (x0 + stepx)
            pg.draw_line((M + cw - ovx, M), (M + cw - ovx, M + ch), color=(0.6, 0.6, 0.6), width=0.4, dashes='[3 3] 0')
        if rr < rows - 1:
            ovy = (y0 + ch) - (y0 + stepy)
            pg.draw_line((M, M + ch - ovy), (M + cw, M + ch - ovy), color=(0.6, 0.6, 0.6), width=0.4, dashes='[3 3] 0')
        pg.insert_text((M, PH - M + 4), f'Tile {letters[rr]}{cc+1}  (row {rr+1} of {rows}, column {cc+1} of {cols}) - '
                       'dashed lines show where the next tile overlaps. Print at 100%.', fontsize=8, fontname='helv', color=(0.3, 0.3, 0.3))
doc.save(out_tiles, garbage=3, deflate=True)
print('tiles', rows, 'x', cols, 'pages', len(doc))
