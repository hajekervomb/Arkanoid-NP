components {
  id: "collisionobject"
  component: "/game_objects/brick.collisionobject"
}
components {
  id: "sprite"
  component: "/game_objects/brick.sprite"
}
components {
  id: "script"
  component: "/scripts/brick.script"
  properties {
    id: "hp"
    value: "1.0"
    type: PROPERTY_TYPE_NUMBER
  }
  properties {
    id: "anim"
    value: "brick_red"
    type: PROPERTY_TYPE_HASH
  }
}
