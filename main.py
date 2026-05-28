import sys
import traceback

def main():
    try:
        from ski_game.game import Game
        game = Game()
        game.run()
    except Exception as e:
        traceback.print_exc()
        try:
            import pygame
            pygame.quit()
        except Exception:
            pass
        input(f'\u7a0b\u5e8f\u51fa\u9519: {e}\n\u6309\u56de\u8f66\u952e\u9000\u51fa...')
        sys.exit(1)

if __name__ == '__main__':
    main()
