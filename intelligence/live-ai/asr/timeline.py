def minute(offset_ms):
    """将非负场次偏移映射为从零开始的分钟。"""
    if offset_ms < 0:
        raise ValueError("negative session offset")
    return offset_ms // 60000
