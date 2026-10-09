// A response row as the model wrote it and as the transcript stored it with labels.
// Keyed by the row's uuid, which is also the `requestId` of the AssistantMessage that draws it,
// so any renderer can show the stored labels.
export type AddressableRow = { original: string; labelled: string }

declare module 'claude-code' {
  interface PluginState {
    addressable: { rows: StateFamily<AddressableRow> }
  }
}
