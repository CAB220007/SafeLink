def create_alarm(device_id, latitude=None, longitude=None):

    if latitude is None or longitude is None:
        latitude = None
        longitude = None

    return {
        "geraet_id": device_id,
        "breitengrad": latitude,
        "laengengrad": longitude
    }
