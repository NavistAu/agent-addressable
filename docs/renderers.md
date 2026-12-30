# Reading labelled text from another mod

The host mod runtime draws a reply from its streamed text and does not redraw it once the reply is stored. `addressable`
labels the stored reply, so its `ui.render` hook swaps the stored text onto the screen. The swap replaces only the
original text inside what the display shows, so anything another mod adds around it, such as a timestamp, stays.

A mod that draws the whole reply itself bypasses that swap. It must read the stored text:

```ts
const { value } = await $.state.get({
  plugin: "addressable",
  key: "rows",
  id: e.requestId,
});
// value is { original, labelled } or undefined
```

`id` is the stored row's uuid, which is also the `requestId` of the `AssistantMessage` that draws it. The type is
declared in `plugin/types/index.d.ts`. Reading the state while drawing subscribes the render to the labels arriving, so
the reply redraws when they land.
