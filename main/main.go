components {
  id: "script"
  component: "/main/main.script"
}
components {
  id: "shake"
  component: "/scripts/screen_shake.script"
}
embedded_components {
  id: "factory_ball"
  type: "factory"
  data: "prototype: \"/game_objects/ball.go\"\n"
}
embedded_components {
  id: "factory_brick"
  type: "factory"
  data: "prototype: \"/game_objects/brick.go\"\n"
}
embedded_components {
  id: "factory_particle"
  type: "factory"
  data: "prototype: \"/game_objects/particle.go\"\n"
}
embedded_components {
  id: "factory_trail"
  type: "factory"
  data: "prototype: \"/game_objects/trail.go\"\n"
}
