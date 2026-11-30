import os
import pickle

from pico2d import *
import game_world
import game_framework
import common

SAVE_PATH = os.path.join(os.path.dirname(__file__), 'save_data.pickle')
SAVE_MESSAGE_DURATION = 2.0
save_message_timer = 0.0
save_font = None


def save_game():
    global save_message_timer

    save_data = {
        'world': game_world.world,
        'player': common.boy,
        'collision_pairs': game_world.collision_pairs,
    }
    with open(SAVE_PATH, 'wb') as file:
        pickle.dump(save_data, file)
    save_message_timer = SAVE_MESSAGE_DURATION


def handle_events():
    event_list = get_events()
    for event in event_list:
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_s:
            save_game()
        # fill here
        else:
            common.boy.handle_event(event)


def init():
    global save_font
    save_font = load_font('ENCR10B.TTF', 24)


def pause():
    common.boy.pause()


def resume():
    pass


def finish():
    global save_font, save_message_timer
    game_world.clear()
    common.boy = None
    save_font = None
    save_message_timer = 0.0


def update():
    global save_message_timer
    game_world.update()
    game_world.handle_collisions()  # 모든 객체를 움직인 다음 충돌을 검사한다.
    save_message_timer = max(0.0, save_message_timer - game_framework.frame_time)


def render():
    clear_canvas()
    game_world.render()
    if save_message_timer > 0.0:
        save_font.draw(20, get_canvas_height() - 40, 'Game Saved!', (255, 255, 255))
    update_canvas()
