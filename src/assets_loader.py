import pygame

from config import ASSETS_PATH
from task import Task
from utils import Size


class AssetsLoader:
    def __init__(self, assets_folder: str):
        self.assets_folder = assets_folder
        self.assets: dict[str, pygame.Surface] = {}

    def get(self, filename: str) -> pygame.Surface:
        if filename not in self.assets:
            self.assets[filename] = pygame.image.load(f'{self.assets_folder}/{filename}.png')
        return self.assets[filename]
    
    def get_with_size(self, filename: str, size: Size) -> pygame.Surface: 
        '''If the asset is already in AssetsLoader.assets, its size will change. '''
        if filename not in self.assets:
            self.assets[filename] = pygame.image.load(f'{self.assets_folder}/{filename}.png')
        self.assets[filename] = pygame.transform.smoothscale(self.assets[filename], size)
        return self.assets[filename]

    def load_multiple_assets(self, filenames: list[str], title: str | None) -> None:
        '''Loads assets at their original size (except if they have been changed with '.get_with_size()').'''
        if title != None:
            total_files = len(filenames)
            for index, f in enumerate(filenames):
                self.get(f)
                Task.get(title).set_progess((index+1)/total_files).print_loading_bar()
            return

        for f in filenames:
            self.get(f)


assets = AssetsLoader(ASSETS_PATH)
