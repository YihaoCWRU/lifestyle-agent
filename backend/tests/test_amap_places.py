from app.agents.places import PlacesAgent


def test_parse_amap_poi_includes_real_address_and_map_url():
    agent = PlacesAgent()
    places = agent._parse_amap_pois(
        [
            {
                "name": "测试咖啡馆",
                "distance": "640",
                "location": "121.4737,31.2304",
                "pname": "上海市",
                "cityname": "上海市",
                "adname": "黄浦区",
                "address": "人民大道100号",
                "biz_ext": {"rating": "4.7"},
            }
        ],
        "cafe",
    )
    assert places[0].source == "amap"
    assert places[0].address == "上海市上海市黄浦区人民大道100号"
    assert places[0].distance_km == 0.64
    assert places[0].walking_minutes == 8
    assert places[0].maps_url is not None
