package dev.live.im.protocol;

public record RoomEvent(String eventId, String roomId, String sessionId, String type) {}
