"""Cayman Quest board data: locations, garages, junctions and roads.

All positions are real-world longitude/latitude (approximate). The generator warps
them onto the board, so George Town gets more room than the quiet East End.
"""

CATS = {
    'beach':     dict(label='Beach',              color='#139FB1', icon='umbrella'),
    'tourist':   dict(label='Tourist Spot',       color='#7A4FC2', icon='camera'),
    'bar':       dict(label='Bar',                color='#DB4A86', icon='martini'),
    'community': dict(label='Community Building', color='#2C8A55', icon='landmark'),
}

SUPPLY = {
    'food': dict(label='Food',          color='#E07B1F', icon='shopping-basket'),
    'home': dict(label='Home Supplies', color='#2F69D6', icon='flashlight'),
    'sand': dict(label='Sandbags',      color='#9A6A38', icon='sandbags'),
}

# id: (label lines, category, lon, lat, extras)
# extras: supply=food|home|sand, deliver=True (Caymankind drop-off), shutdown=True (closes in Island Shutdown)
LOCATIONS = {
    # ---- Beaches ----
    'barkers':        (['Barkers'],               'beach', -81.3660, 19.3868, {}),
    'seven_mile':     (['Seven Mile', 'Beach'],   'beach', -81.3955, 19.3520, {}),
    'smiths_cove':    (["Smith's Cove"],          'beach', -81.3908, 19.2748, {}),
    'spotts':         (['Spotts'],                'beach', -81.3120, 19.2738, {}),
    'frank_sound':    (['Frank Sound'],           'beach', -81.1600, 19.2985, {}),
    'gun_bay':        (['Gun Bay'],               'beach', -81.0890, 19.3200, {}),
    'old_man_bay':    (['Old Man Bay'],           'beach', -81.1555, 19.3492, {}),
    'starfish_point': (['Starfish Point'],        'beach', -81.2855, 19.3600, {}),
    # ---- Tourist spots ----
    'hell':           (['Hell'],                  'tourist', -81.4040, 19.3878, {}),
    'mastic_trail':   (['Mastic Trail'],          'tourist', -81.1990, 19.3262, {}),
    'pedro':          (['Pedro St. James'],       'tourist', -81.2790, 19.2632, {}),
    'stingray_city':  (['Stingray City'],         'tourist', -81.3020, 19.3920, {}),
    'national_museum':(['National', 'Museum'],    'tourist', -81.3860, 19.2962, {}),
    'national_gallery':(['National', 'Gallery'],  'tourist', -81.3818, 19.3112, {}),
    'turtle_centre':  (['Turtle', 'Sanctuary'],   'tourist', -81.4160, 19.3840, {}),
    'botanic':        (['Botanical', 'Gardens'],  'tourist', -81.1685, 19.3125, {}),
    'crystal_caves':  (['Crystal Caves'],         'tourist', -81.1880, 19.3490, {}),
    'blowholes':      (['Blowholes'],             'tourist', -81.1320, 19.2950, {}),
    # ---- Bars ----
    'sunset_house':   (['Sunset House'],          'bar', -81.3893, 19.2838, {'shutdown': True}),
    'macabuca':       (['Macabuca'],              'bar', -81.4185, 19.3740, {'shutdown': True}),
    'fidel_murphys':  (["Fidel Murphy's"],        'bar', -81.3878, 19.3180, {'shutdown': True}),
    'czech_inn':      (['Czech Inn'],             'bar', -81.2280, 19.2900, {'shutdown': True}),
    'rum_point':      (['Rum Point', 'Beach Club'], 'bar', -81.2715, 19.3690, {'shutdown': True}),
    'mango_tree':     (['Mango Tree'],            'bar', -81.3655, 19.2925, {'shutdown': True}),
    'kellys':         (["Kelly's"],               'bar', -81.4095, 19.3668, {'shutdown': True}),
    'eagle_rays':     (['Eagle Rays'],            'bar', -81.3905, 19.2797, {'shutdown': True}),
    'saltys':         (["Salty's"],               'bar', -81.3350, 19.2800, {'shutdown': True}),
    'everglo':        (['Everglo'],               'bar', -81.2650, 19.2760, {'shutdown': True}),
    'pirates_cove':   (['Pirates Cove'],          'bar', -81.2020, 19.2930, {'shutdown': True}),
    # ---- Community buildings ----
    'government':     (['Government', 'Building'], 'community', -81.3800, 19.2895, {'supply': 'sand', 'shutdown': True}),
    'al_thompsons':   (["A.L. Thompson's"],       'community', -81.3678, 19.3058, {'supply': 'home'}),
    'kirk_home':      (['Kirk Home'],             'community', -81.3765, 19.3062, {'supply': 'home'}),
    'lions_club':     (['Lions Club'],            'community', -81.3462, 19.2868, {'deliver': True}),
    'humane_society': (['Humane', 'Society'],     'community', -81.3875, 19.3805, {'deliver': True}),
    'parrot_sanctuary': (['Parrot', 'Sanctuary'], 'community', -81.0965, 19.3030, {'deliver': True}),
    'camana_bay':     (['Camana Bay'],            'community', -81.3800, 19.3265, {'supply': 'sand'}),
    'fosters_wb':     (["Foster's", 'West Bay'],  'community', -81.3905, 19.3735, {'supply': 'food'}),
    'fosters_ee':     (["Foster's", 'East End'],  'community', -81.1150, 19.2965, {'supply': 'food'}),
    'cost_u_less':    (['Cost-U-Less'],           'community', -81.3880, 19.3315, {'supply': 'home'}),
    'airport':        (['Airport'],               'community', -81.3540, 19.2928, {'shutdown': True, 'icon': 'plane'}),
    'shelter_ee':     (['Hurricane Shelter', 'East End'], 'community', -81.1050, 19.3000, {'supply': 'sand', 'deliver': True}),
    'shelter_bt':     (['Hurricane Shelter', 'Bodden Town'], 'community', -81.2500, 19.2840, {'supply': 'sand', 'deliver': True}),
    'kirk_market':    (['Kirk Market'],           'community', -81.3725, 19.2905, {'supply': 'food'}),
}

GARAGE_COLORS = {
    'red':    dict(fill='#D62839', ink='#FFFFFF', name='Red'),
    'blue':   dict(fill='#1F56B8', ink='#FFFFFF', name='Blue'),
    'yellow': dict(fill='#F5C518', ink='#1E1E1E', name='Yellow'),
    'orange': dict(fill='#F07B1A', ink='#FFFFFF', name='Orange'),
    'white':  dict(fill='#FFFFFF', ink='#1E1E1E', name='White'),
    'black':  dict(fill='#1E1E1E', ink='#FFFFFF', name='Black'),
}

GARAGES = {
    'g_red':    ('red',    -81.3925, 19.3398),   # Seven Mile Beach
    'g_blue':   ('blue',   -81.3700, 19.2712),   # South Sound
    'g_yellow': ('yellow', -81.2980, 19.2745),   # Savannah
    'g_black':  ('black',  -81.2222, 19.2910),   # Breakers
    'g_white':  ('white',  -81.1730, 19.3478),   # North Side (Old Man Bay)
    'g_orange': ('orange', -81.1050, 19.3445),   # East End / Colliers
}

JUNCTIONS = {
    'J_WB':  (-81.3985, 19.3700),
    'J_WBN': (-81.3925, 19.3868),
    'J_GTN': (-81.3840, 19.3045),
    'J_GTS': (-81.3880, 19.2880),
    'J_AP':  (-81.3552, 19.2995),
    'J_RB':  (-81.3368, 19.2800),
    'J_PED': (-81.2850, 19.2745),
    'J_FS':  (-81.1720, 19.2990),
    'J_MT':  (-81.1700, 19.3270),
    'J_OMB': (-81.1650, 19.3465),
}

# Each road: (name, [stops and (lon, lat) shape points], options)
ROUTES = [
    ('wb_loop', ['J_WB', 'kellys', 'macabuca', 'turtle_centre', 'hell',
                 'J_WBN', 'humane_society', 'fosters_wb', 'J_WB'], {}),
    ('barkers', ['J_WBN', (-81.3800, 19.3890), 'barkers'], {}),
    ('corridor', ['J_WB', (-81.3975, 19.3640), 'seven_mile', 'g_red', 'cost_u_less', 'camana_bay',
                  'fidel_murphys', 'national_gallery', 'J_GTN'], {}),
    ('harbour', ['J_GTN', 'national_museum', 'J_GTS'], {}),
    ('south_sound', ['J_GTS', 'sunset_house', 'eagle_rays', 'smiths_cove', (-81.3840, 19.2692),
                     'g_blue', (-81.3520, 19.2748), 'J_RB'], {}),
    ('elgin', ['J_GTS', 'government', 'kirk_market', 'mango_tree', 'J_AP'], {}),
    ('north_sound_rd', ['J_GTN', 'kirk_home', 'al_thompsons', 'J_AP'], {}),
    ('crewe', ['J_AP', 'airport', 'lions_club', 'J_RB'], {}),
    ('south_coast', ['J_RB', 'saltys', 'spotts', 'g_yellow', 'J_PED', 'everglo', 'shelter_bt',
                     'czech_inn', 'g_black', 'pirates_cove', 'J_FS'], {}),
    ('pedro', ['J_PED', 'pedro'], {}),
    ('east_end', ['J_FS', 'frank_sound', 'blowholes', 'fosters_ee', 'shelter_ee', 'parrot_sanctuary',
                  'gun_bay'], {}),
    ('queens_hwy', ['gun_bay', (-81.0870, 19.3350), 'g_orange', (-81.1300, 19.3500), 'old_man_bay',
                    'J_OMB'], {}),
    ('frank_sound_rd', ['J_FS', 'botanic', 'J_MT', 'J_OMB'], {}),
    ('mastic', ['J_MT', 'mastic_trail'], {}),
    ('north_side', ['J_OMB', 'g_white', 'crystal_caves', (-81.2150, 19.3525), (-81.2400, 19.3540), 'rum_point',
                    'starfish_point'], {}),
    ('boat', ['rum_point', (-81.2850, 19.3800), 'stingray_city'], {'boat': True}),
]

# Sea link across the North Sound: Barkers <-> Stingray City (and on to Rum Point).
# Boats stop for good at the Tropical Storm Warning (round 16); cars at sea return to the nearest dock.
BOAT_LINK_ROUTE = ('boat_wb', ['barkers', (-81.3540, 19.3870), (-81.3280, 19.3915), 'stingray_city'], {'boat': True})
BOAT_LINK = True
# squares between two stops, where the automatic count would put one on a fold crease
SEG_COUNTS = {'boat_wb:barkers>stingray_city': 4}
BOAT_RULE = 'storm'          # chosen after simulating 'always' | 'day' | 'storm' | 'day+storm'


def routes(include_link=None):
    inc = BOAT_LINK if include_link is None else include_link
    return ROUTES + ([BOAT_LINK_ROUTE] if inc else [])
