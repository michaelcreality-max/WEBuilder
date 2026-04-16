import { useEffect, useRef } from "react";
import { wsUrl } from "../api";

export function useSocket({ enabled, projectId, onMessage }) {
  const socketRef = useRef(null);
  const onMessageRef = useRef(onMessage);

  useEffect(() => {
    onMessageRef.current = onMessage;
  }, [onMessage]);

  useEffect(() => {
    if (!enabled || !projectId) {
      return undefined;
    }

    const socket = new WebSocket(wsUrl());
    socketRef.current = socket;

    socket.addEventListener("open", () => {
      socket.send(JSON.stringify({ type: "subscribe", projectId }));
    });

    socket.addEventListener("message", (event) => {
      const payload = JSON.parse(event.data);
      onMessageRef.current(payload);
    });

    return () => {
      socket.close();
    };
  }, [enabled, projectId]);

  return socketRef;
}
