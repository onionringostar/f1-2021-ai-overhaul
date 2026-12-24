"""Which game the tools work on. The F1 2021 mod is the default; F1_MOD_GAME=2020 selects the F1 2020 mod.

Both mods share these tools. Everything that differs is here: the program names, the known original database, the asset
folder, and HOME, the folder that holds the mod's own files (mod/, data/, backups/, mod_config.json).
F1 2020: HOME is the f1_2020 folder in the repository. In the F1 2020 release zip those files are at the top.
"""
import os

TOOLS = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(TOOLS)
KEY = os.environ.get('F1_MOD_GAME', '2021')

if KEY == '2021':
    TITLE = 'F1 2021'
    VERSION = 'v12.2'
    EXES = ('F1_2021_dx12.exe',)
    ASSETS = '2021_asset_groups'
    STOCK_DB = {'f14e5178ad0d6f231863cbe9b3adc7b4f6d78612a1d108f95a53805992c0d4e2': '1.18.874931'}
    HOME = PROJECT
    TABLES = TOOLS              # track_files.tsv, stock_tracks.tsv, balanced_rules.json
    HUMAN_SLOT = 'entrants.drivers.driver_1.'
    GRID = ('lewis_hamilton valtteri_bottas max_verstappen sergio_perez lando_norris daniel_ricciardo charles_leclerc '
            'carlos_sainz-jr pierre_gasly yuki_tsunoda fernando_alonso esteban_ocon sebastian_vettel lance_stroll '
            'kimi_raikkonen antonio_giovinazzi george_russell nicholas_latifi mick_schumacher nikita_mazepin').split()
    ONLY_CHANGED_TRACKS = False
    NOT_USED = ('mod/gamedb/classic_cars.txt',)  # F1 2021 has no drivable classic cars
elif KEY == '2020':
    TITLE = 'F1 2020'
    VERSION = 'v1.1'
    EXES = ('F1_2020_dx12.exe', 'F1_2020.exe')
    ASSETS = '2020_asset_groups'
    STOCK_DB = {'3c140ef3bad0e20d537df7fe0bbb3f740693bd33acc89b06f2071d4560c39a7f': 'F1 2020, last version'}
    HOME = os.path.join(PROJECT, 'f1_2020')
    if not os.path.isdir(HOME):
        HOME = PROJECT
    TABLES = os.path.join(HOME, 'data')
    HUMAN_SLOT = 'entrants.drivers.driver_90.'
    GRID = ('lewis_hamilton valtteri_bottas max_verstappen alexander_albon charles_leclerc sebastian_vettel lando_norris '
            'carlos_sainz-jr daniel_ricciardo esteban_ocon sergio_perez lance_stroll pierre_gasly daniil_kvyat '
            'kimi_raikkonen antonio_giovinazzi romain_grosjean kevin_magnussen george_russell nicholas_latifi').split()
    ONLY_CHANGED_TRACKS = True  # track files are up to 290 MB: leave the ones with nothing to change alone
    # F1 2020 already ships the variety organic.txt restores, and rates its whole grid itself
    NOT_USED = ('mod/gamedb/organic.txt', 'mod/gamedb/driver_base_ratings.csv')
else:
    raise SystemExit('F1_MOD_GAME must be 2020 or 2021, not %r' % KEY)

TRACKS = ASSETS + '/environment_package/tracks'
EXE = EXES[0]
EXE_TEXT = ' or '.join(EXES)
