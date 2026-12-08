import pygame

from paths import asset
from settings import weapon_data
from support import import_folder

ACTION_KEYS = (pygame.K_SPACE, pygame.K_LCTRL, pygame.K_q)


class Player(pygame.sprite.Sprite):
    def __init__(self, pos, groups, obstacle_sprites, create_attack, destroy_attack):
        super().__init__(groups)

        # graphics setup
        self.import_player_assets()
        self.image = self.animations["down_idle"][0]
        self.rect = self.image.get_rect(topleft=pos)
        self.hitbox = self.rect.inflate(0, -26)
        self.status = "down"
        self.frame_index = 0
        self.animation_speed = 0.15

        # Movement
        self.direction = pygame.math.Vector2()
        self.speed = 5
        self.attacking = False
        self.attack_cooldown = 400
        self.attack_time = None
        self.attack_duration = self.attack_cooldown

        self.obstacle_sprites = obstacle_sprites

        # weapon
        self.create_attack = create_attack
        self.destroy_attack = destroy_attack
        self.weapon_index = 0
        self.weapon = list(weapon_data.keys())[self.weapon_index]
        self.can_switch_weapon = True
        self.weapon_switch_time = None
        self.switch_duration_cooldown = 200

        self.action_keys_down: set[int] = set()

    def import_player_assets(self):
        self.animations = {
            "up": [],
            "down": [],
            "left": [],
            "right": [],
            "right_idle": [],
            "left_idle": [],
            "up_idle": [],
            "down_idle": [],
            "right_attack": [],
            "left_attack": [],
            "up_attack": [],
            "down_attack": [],
        }
        for animation in self.animations:
            self.animations[animation] = import_folder(asset("graphics", "player", animation))

    def input(self):
        keys = pygame.key.get_pressed()
        down = {key for key in ACTION_KEYS if keys[key]}
        just_pressed = down - self.action_keys_down
        self.action_keys_down = down

        if not self.attacking:
            # Movement input
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                self.direction.y = -1
                self.status = "up"

            elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
                self.direction.y = 1
                self.status = "down"
            else:
                self.direction.y = 0

            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.direction.x = 1
                self.status = "right"

            elif keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.direction.x = -1
                self.status = "left"
            else:
                self.direction.x = 0

            # Attack input
            if pygame.K_SPACE in just_pressed:
                self.attacking = True
                self.attack_time = pygame.time.get_ticks()
                self.attack_duration = self.attack_cooldown + weapon_data[self.weapon]["cooldown"]
                self.create_attack()

            # Magic input
            if pygame.K_LCTRL in just_pressed:
                self.attacking = True
                self.attack_time = pygame.time.get_ticks()
                self.attack_duration = self.attack_cooldown
                print("magic")

            if pygame.K_q in just_pressed and self.can_switch_weapon:
                self.can_switch_weapon = False
                self.weapon_switch_time = pygame.time.get_ticks()
                if self.weapon_index < len(list(weapon_data.keys())) - 1:
                    self.weapon_index += 1
                else:
                    self.weapon_index = 0

                self.weapon = list(weapon_data.keys())[self.weapon_index]

    def get_status(self):
        # idle status
        if (
            self.direction.x == 0
            and self.direction.y == 0
            and "idle" not in self.status
            and "attack" not in self.status
        ):
            self.status = self.status + "_idle"

        if self.attacking:
            self.direction.x = 0
            self.direction.y = 0
            if "attack" not in self.status:
                if "idle" in self.status:
                    # overwrite idle
                    self.status = self.status.replace("_idle", "_attack")
                else:
                    self.status = self.status + "_attack"
        else:
            if "attack" in self.status:
                self.status = self.status.replace("_attack", "")

    def move(self, speed):
        if self.direction.magnitude() != 0:
            self.direction = self.direction.normalize()

        self.hitbox.x += self.direction.x * speed
        self.collision("horizontal")

        self.hitbox.y += self.direction.y * speed
        self.collision("vertical")
        # self.rect.center += self.direction * speed

        self.rect.center = self.hitbox.center

    def collision(self, direction):
        if direction == "horizontal":
            for sprite in self.obstacle_sprites:
                if not sprite.hitbox.colliderect(self.hitbox):
                    continue
                if self.direction.x > 0:  # moving right
                    self.hitbox.right = sprite.hitbox.left
                elif self.direction.x < 0:  # mvoing left
                    self.hitbox.left = sprite.hitbox.right

        if direction == "vertical":
            for sprite in self.obstacle_sprites:
                if not sprite.hitbox.colliderect(self.hitbox):
                    continue
                if self.direction.y > 0:  # moving down
                    self.hitbox.bottom = sprite.hitbox.top
                elif self.direction.y < 0:  # moving up
                    self.hitbox.top = sprite.hitbox.bottom

    def cooldowns(self):
        current_time = pygame.time.get_ticks()

        if self.attacking and current_time - self.attack_time >= self.attack_duration:
            self.attacking = False
            self.destroy_attack()

        if (
            not self.can_switch_weapon
            and current_time - self.weapon_switch_time >= self.switch_duration_cooldown
        ):
            self.can_switch_weapon = True

    def animate(self):
        animation = self.animations[self.status]

        # loop over the frame index
        self.frame_index += self.animation_speed
        if self.frame_index >= len(animation):
            self.frame_index = 0

        # set the image
        self.image = animation[int(self.frame_index)]
        self.rect = self.image.get_rect(center=self.hitbox.center)

    def update(self):
        self.input()
        self.cooldowns()
        self.get_status()
        self.animate()
        self.move(self.speed)
