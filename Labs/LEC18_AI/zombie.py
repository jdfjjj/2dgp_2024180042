import random
import math

import py_trees
from pico2d import load_image, load_font, draw_rectangle, get_canvas_width, get_canvas_height

import common
import game_framework
import game_world

TARGET_KEY = '/target'
INITIAL_TARGET = (1000, 1000)

# 좀비 달리기 속력: km/h -> 픽셀/초
PIXEL_PER_METER = (10.0 / 0.3)  # 10 pixel 30 cm
RUN_SPEED_KMPH = 10.0  # Km / Hour
RUN_SPEED_MPM = (RUN_SPEED_KMPH * 1000.0 / 60.0)
RUN_SPEED_MPS = (RUN_SPEED_MPM / 60.0)
RUN_SPEED_PPS = (RUN_SPEED_MPS * PIXEL_PER_METER)
CHASE_DISTANCE = 7 * PIXEL_PER_METER

# 좀비 애니메이션 속도: 0.5초에 10프레임
TIME_PER_ACTION = 0.5
ACTION_PER_TIME = 1.0 / TIME_PER_ACTION
FRAMES_PER_ACTION = 10

ANIMATION_NAMES = ['Walk', 'Idle']


def move_towards(zombie, target_x, target_y):
    dx = target_x - zombie.x
    dy = target_y - zombie.y
    distance = math.hypot(dx, dy)

    if distance <= 10:
        zombie.state = 'Idle'
        zombie.speed = 0.0
        return py_trees.common.Status.SUCCESS

    zombie.dir = math.atan2(dy, dx)
    zombie.speed = RUN_SPEED_PPS
    zombie.state = 'Walk'
    step = min(zombie.speed * game_framework.frame_time, distance)
    zombie.x += math.cos(zombie.dir) * step
    zombie.y += math.sin(zombie.dir) * step
    return py_trees.common.Status.RUNNING


class IsBoyNearby(py_trees.behaviour.Behaviour):
    def __init__(self, zombie):
        super().__init__(name='IsBoyNearby')
        self.zombie = zombie

    def update(self):
        boy = common.boy
        if boy is None:
            return py_trees.common.Status.FAILURE

        distance = math.hypot(boy.x - self.zombie.x, boy.y - self.zombie.y)
        if distance <= CHASE_DISTANCE:
            return py_trees.common.Status.SUCCESS
        return py_trees.common.Status.FAILURE


class MoveToBoy(py_trees.behaviour.Behaviour):
    def __init__(self, zombie):
        super().__init__(name='MoveToBoy')
        self.zombie = zombie

    def update(self):
        boy = common.boy
        if boy is None:
            return py_trees.common.Status.FAILURE

        py_trees.blackboard.Blackboard.set(TARGET_KEY, (boy.x, boy.y))
        return move_towards(self.zombie, boy.x, boy.y)


class SetPatrolLocation(py_trees.behaviour.Behaviour):
    def __init__(self, zombie):
        super().__init__(name='SetPatrolLocation')
        self.zombie = zombie

    def update(self):
        target = self.zombie.patrol_locations[self.zombie.patrol_index]
        py_trees.blackboard.Blackboard.set(TARGET_KEY, target)
        return py_trees.common.Status.SUCCESS


class AdvancePatrolLocation(py_trees.behaviour.Behaviour):
    def __init__(self, zombie):
        super().__init__(name='AdvancePatrolLocation')
        self.zombie = zombie

    def update(self):
        self.zombie.patrol_index = (
            self.zombie.patrol_index + 1
        ) % len(self.zombie.patrol_locations)
        return py_trees.common.Status.SUCCESS


class MoveToTargetLocation(py_trees.behaviour.Behaviour):
    def __init__(self, zombie):
        super().__init__(name='MoveToTargetLocation')
        self.zombie = zombie

    def update(self):
        target_x, target_y = py_trees.blackboard.Blackboard.get(TARGET_KEY)
        return move_towards(self.zombie, target_x, target_y)


class Zombie:
    images = None
    font = None
    marker_image = None

    def load_images(self):
        if Zombie.images is None:
            Zombie.images = {
                name: [load_image(f'./zombie/{name} ({i}).png') for i in range(1, 11)]
                for name in ANIMATION_NAMES
            }
            Zombie.font = load_font('ENCR10B.TTF', 40)
            Zombie.marker_image = load_image('hand_arrow.png')

    def __init__(self, x=None, y=None):
        self.load_images()
        self.x = x if x is not None else random.randint(100, get_canvas_width() - 100)
        self.y = y if y is not None else random.randint(100, get_canvas_height() - 100)
        self.dir = 0.0  # 이동 방향 (라디안)
        self.speed = 0.0
        self.frame = random.randint(0, 9)
        self.state = 'Idle'
        self.ball_count = 0  # 주운 공의 개수
        self.patrol_locations = [
            (43, 274), (1118, 274), (1050, 494), (575, 804),
            (235, 991), (575, 804), (1050, 494), (1118, 274),
        ]
        self.patrol_index = 0

        py_trees.blackboard.Blackboard.set(TARGET_KEY, INITIAL_TARGET)
        chase = py_trees.composites.Sequence(name='Chase', memory=False)
        chase.add_children([
            IsBoyNearby(self),
            MoveToBoy(self),
        ])
        patrol = py_trees.composites.Sequence(name='Patrol', memory=True)
        patrol.add_children([
            SetPatrolLocation(self),
            MoveToTargetLocation(self),
            AdvancePatrolLocation(self),
        ])
        root = py_trees.composites.Selector(
            name='ChaseOrPatrol',
            memory=False,
            children=[chase, patrol],
        )
        self.behaviour_tree = py_trees.trees.BehaviourTree(root)
        self.behaviour_tree.setup(timeout=15)

    def update(self):
        dt = game_framework.frame_time
        self.frame = (self.frame + FRAMES_PER_ACTION * ACTION_PER_TIME * dt) % FRAMES_PER_ACTION
        self.behaviour_tree.tick()

    def draw(self):
        image = Zombie.images[self.state][int(self.frame)]
        if math.cos(self.dir) < 0:  # 왼쪽을 향하고 있으면 좌우 반전
            image.composite_draw(0, 'h', self.x, self.y, 100, 100)
        else:
            image.draw(self.x, self.y, 100, 100)
        Zombie.font.draw(self.x - 10, self.y + 60, f'{self.ball_count}', (0, 0, 255))
        target_x, target_y = py_trees.blackboard.Blackboard.get(TARGET_KEY)
        Zombie.marker_image.draw(target_x + 25, target_y - 25)  # 목표 위치 표시
        draw_rectangle(*self.get_bb())

    # 바운딩 박스: (left, bottom, right, top)
    def get_bb(self):
        return self.x - 50, self.y - 50, self.x + 50, self.y + 50

    def handle_collision(self, group, other):
        if group == 'zombie:ball':
            self.ball_count += 1
