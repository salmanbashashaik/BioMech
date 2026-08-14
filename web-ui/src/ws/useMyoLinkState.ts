import { useSyncExternalStore } from "react";

import { getSnapshot, subscribe, type MyoLinkState } from "./store";

export function useMyoLinkState(): MyoLinkState {
  return useSyncExternalStore(subscribe, getSnapshot);
}
