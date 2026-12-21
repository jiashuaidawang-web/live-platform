package dev.live.server.session;

public enum SessionState {
    READY, CHECKING, LIVE, RECONNECTING, ENDED;

    public boolean canMoveTo(SessionState next) {
        return switch (this) {
            case READY -> next == CHECKING;
            case CHECKING -> next == LIVE || next == READY;
            case LIVE -> next == RECONNECTING || next == ENDED;
            case RECONNECTING -> next == LIVE || next == ENDED;
            case ENDED -> false;
        };
    }
}
