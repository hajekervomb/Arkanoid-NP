components {
  id: "sprite"
  component: "/game_objects/particle.sprite"
}
components {
  id: "script"
  component: "/scripts/trail.script"
  properties {
    id: "life"
    value: "0.16"
    type: PROPERTY_TYPE_NUMBER
  }
  properties {
    id: "trail_scale"
    value: "0.62"
    type: PROPERTY_TYPE_NUMBER
  }
}
