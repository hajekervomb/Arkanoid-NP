components {
  id: "sprite"
  component: "/game_objects/particle.sprite"
}
components {
  id: "script"
  component: "/scripts/particle.script"
  properties {
    id: "anim"
    value: "brick_red"
    type: PROPERTY_TYPE_HASH
  }
  properties {
    id: "life"
    value: "0.7"
    type: PROPERTY_TYPE_NUMBER
  }
  properties {
    id: "shard_scale"
    value: "0.22"
    type: PROPERTY_TYPE_NUMBER
  }
}
