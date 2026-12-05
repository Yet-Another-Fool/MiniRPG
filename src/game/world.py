import csv
from typing import Literal

from utils import FilePath, Position
from .collider_and_entity import Collider, Entity
from .player import Player
from config import TILE_SIZE, PLAYER_SKINS_PATH, PLAYER_STARTING_POSITION, MULTIPLICATIVE_FRICTION
from assets_loader import assets
from task import Task
from .game import Game


type Level = Literal['ground', 'decors', 'objects']


class World:
    def __init__(self, game: Game, ground_filepath: str, decors_filepath: str, objects_filepath: str):
        self.game = game

        self.filepaths: dict[Level, FilePath] = {
            'ground': ground_filepath,
            'decors': decors_filepath,
            'objects': objects_filepath,
        }

        self.world_storage: dict[Level, dict[Position, FilePath]] = {
            'ground': {},       
            'decors': {},       
            'objects': {}, 
        }
        '''This dict is only useful to render things. Basically, it only contains positions (tuples) and filepaths (str), which are used in Rendering.'''
        # TODO: just fix this and evrything related to it (for example in rendering)

        self.blocks_intervals: tuple[tuple[int, int], tuple[int, int]] = ((0, 0), (0, 0))
        '''The intervals of the map, in blocks, in this format : ((min_x, max_x), (min_y, max_y)).
        Needs to be computed with '.self.load_things('ground')' followed by '.calculate_world_intervals_and_size().'''
        self.blocks_size: tuple[int, int] = (0, 0)
        '''The size of the map, in blocks, in this format : (x, y).
        Needs to be computed with '.self.load_things('ground')' followed by '.calculate_world_intervals_and_size().'''

        self.colliders: dict[str, Collider] = {}
        '''Each key is an id (a collider name/type and its number), each value a Collider.'''
        self.entities: dict[str, Entity] = {}
        '''Each key is an id (an entity name/type and its number), each value an Entity.'''

        self.collider_range = (self.game.w // TILE_SIZE)
        self.loaded_colliders = {}

        self.entity_range = (self.game.w // TILE_SIZE) * 2
        self.loaded_entities = {}

        self.load_things('ground')
        self.load_things('decors')
        self.load_things('objects')

        self.calculate_world_intervals_and_size()

        self.load_colliders()
        self.load_entities()

    def calculate_world_intervals_and_size(self):
        mini_x, maxi_x = float("inf"), float("-inf")
        mini_y, maxi_y = float("inf"), float("-inf")

        for key in self.world_storage['ground'].keys():
            if key[0] < mini_x:
                mini_x = key[0]
            if key[0] > maxi_x:
                maxi_x = key[0]

            if key[1] < mini_y:
                mini_y = key[1]
            if key[1] > maxi_y:
                maxi_y = key[1]

        self.blocks_intervals = ((mini_x, maxi_x), (mini_y, maxi_y)) # type: ignore
        self.blocks_size = (
            self.blocks_intervals[0][1] - self.blocks_intervals[0][0] + 1,
            self.blocks_intervals[1][1] - self.blocks_intervals[1][0] + 1,
            )

    def load_things(self, filepath_name: Level, storage_name: Level | None = None):
        filepath = self.filepaths[filepath_name]
        if storage_name == None:
            storage_name = filepath_name

        filenames = []
        with open(filepath, 'r') as f:
            for iy, ligne in enumerate(csv.reader(f)):
                for ix, element in enumerate(ligne):
                    if len(element) > 1:
                        self.world_storage[storage_name][(ix, iy)] = element
                        if element not in filenames:
                            filenames.append(element)

        assets.load_multiple_assets(filenames, f'{filepath_name} assets')


    def load_colliders(self):
        index = 0
        total = len(self.world_storage['objects'])
        assert isinstance(self.world_storage['objects'], dict)
        for position, name in self.world_storage['objects'].items():
            collider = Collider(name, name, position)
            self.add_collider(name, collider)
            Task.get('colliders').set_progess((index + 1) / total).print_loading_bar()
            index += 1

    def load_entities(self): # TODO (linked to the SavesHandler maybe ? or just a dict of entities in config.py ?)
        x_interval, y_interval = (self.blocks_intervals[0][0], self.blocks_intervals[0][1] - 1), (self.blocks_intervals[1][0], self.blocks_intervals[1][1] - 1)
        # TODO: find out why i need the '-1' (without it, the entities can go out of the map)
        entities_to_load = [ # temporary
            {'name':'player', 'asset_filepath':f'{PLAYER_SKINS_PATH}personnage sud 00', 'starting_position':PLAYER_STARTING_POSITION, 'x_interval':x_interval, 'y_interval':y_interval},
            {'name':'player', 'asset_filepath':f'{PLAYER_SKINS_PATH}personnage sud 00', 'starting_position':(x_interval[0], y_interval[0]), 'x_interval':x_interval, 'y_interval':y_interval},
            {'name':'player', 'asset_filepath':f'{PLAYER_SKINS_PATH}personnage sud 00', 'starting_position':(x_interval[1], y_interval[0]), 'x_interval':x_interval, 'y_interval':y_interval},
            {'name':'player', 'asset_filepath':f'{PLAYER_SKINS_PATH}personnage sud 00', 'starting_position':(x_interval[0], y_interval[1]), 'x_interval':x_interval, 'y_interval':y_interval},
            {'name':'player', 'asset_filepath':f'{PLAYER_SKINS_PATH}personnage sud 00', 'starting_position':(x_interval[1], y_interval[1]), 'x_interval':x_interval, 'y_interval':y_interval},
        ]

        total = len(entities_to_load)
        for index, entity_dict in enumerate(entities_to_load):
            if entity_dict['name'] == 'player':
                entity = Player(entity_dict['name'], entity_dict['asset_filepath'], entity_dict['starting_position'], entity_dict['x_interval'], entity_dict['y_interval'])
            else:
                entity = Entity(entity_dict['name'], entity_dict['asset_filepath'], entity_dict['starting_position'], entity_dict['x_interval'], entity_dict['y_interval'])
            # TODO: is there a better way to do this ? is there a way to not check the name of the entity and still create it using the right class ?

            self.add_entity(entity_dict['name'], entity)
            Task.get('entities').set_progess((index+1)/total).print_loading_bar()

        #TODO: all those players are temporary, it's only to explore the map faster by using entity switching (pressing 'C'), 
        # and it makes my life easier (walking is too slow, i dont have the patience :) )

    def add_collider(self, collider_name, collider: 'Collider'):
        i = 0
        while True:
            id = f'{collider_name} {i}'
            if id not in self.colliders.keys():
                self.colliders[id] = collider
                break
            i += 1

    def add_entity(self, entity_name, entity: 'Entity'):
        i = 0
        while True:
            id = f'{entity_name} {i}'
            if id not in self.entities.keys():
                self.entities[id] = entity
                break
            i += 1

    def compute_loaded_colliders(self):
        '''This method detects which colliders are currently in range and stores them in 'self.loaded_colliders'. 
        Colliders outside of this range will not be checked for collisons (to prevent lag).'''
        self.loaded_colliders = {}
        player = self.entities[self.game.player_id]
        for id, collider in self.colliders.items():
            #if collider.calc_distance(player) <= self.collider_range:
            if collider.calc_distance_squared(player) <= self.collider_range ** 2:
                collider.calc_position_on_screen(self.game.rendering.offset_x, self.game.rendering.offset_y)
                self.loaded_colliders[id] = collider

    def compute_loaded_entities(self):
        '''This method detects which entities are currently in range and stores them in 'self.loaded_entities'. 
        Entities outside of this range will not do anything (to prevent lag).'''
        self.loaded_entities = {}
        player = self.entities[self.game.player_id]
        for id, entity in self.entities.items():
            #if entity.calc_distance(player) <= self.entity_range:
            if entity.calc_distance_squared(player) <= self.entity_range ** 2:
                entity.calc_position_on_screen(self.game.rendering.offset_x, self.game.rendering.offset_y)
                self.loaded_entities[id] = entity

    def compute_movements(self, delta: int | float):
        self.compute_loaded_colliders()
        self.compute_loaded_entities()        

        for id in self.loaded_entities.keys():
            collisions_to_check = self.loaded_entities | self.loaded_colliders
            collisions_to_check.pop(id) # to remove the current entity (to prevent checking its collision with itself)

            collisions_list = []
            for key, value in collisions_to_check.items():
                collisions_list.append(value)
            # to only keep the hitboxes to check in a list (no need for a dict)

            # pour update à la fois dans 'loaded_entities' et 'entities'
            self.loaded_entities[id] = self.entities[id] \
                .apply_movement_v2(delta, collisions_list, self.game.rendering.offset_x, self.game.rendering.offset_y) \
                .apply_multiplicative_friction(MULTIPLICATIVE_FRICTION, self.game.delta) \
                .compute_animation() 
            # parce que sinon bugs :/
            # >> exemple : entity_1 bouge de (0, 1) en (1, 1). entity_2 bouge de (1, 0) en (1, 1). 
            # >>           si on update pas entity_1 dans loaded_entities, entity_2 pourra aussi aller en (1, 1).

        self.center_camera(self.game.player_id)

    def center_camera(self, entity_id):
        pos = (
            - int((self.entities[entity_id].position[0] + 0.5) * TILE_SIZE - self.game.w / 2),
            - int((self.entities[entity_id].position[1] + 0.5) * TILE_SIZE - self.game.h / 2),
        )
        self.game.rendering.set_offset(pos[0], pos[1])

    def get_new_player_id(self, current_id: str): # only useful if we want to control another entity
        entity_list = []
        for id in self.entities.keys():
            entity_list.append(id)

        for index, id in enumerate(entity_list):
            if id == current_id:
                return entity_list[(index + 1) % len(entity_list)]
        return entity_list[0]
