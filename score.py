"""Pure Lambda handler. Points are rounded individually."""
def handler(event, context=None):
    item, old = event['item'], event.get('previous')
    views = item['views']
    jump = old['rank'] - item['rank'] if old else 0
    growth = (views - old['views']) / max(old['views'], 1) if old else 0
    engagement = (item['likes'] + item['comments']) / max(views, 1)
    def points(value, cap, weight):
        return round(weight * min(1, max(0, value / cap)))
    parts = dict(rank=points(jump, 30, 45), growth=points(growth, 1, 35),
                 engagement=points(engagement, .1, 20))
    score = sum(parts.values())
    return dict(score=score, parts=parts, jump=jump, growth_pct=round(100*growth, 2),
                engagement_pct=round(100*engagement, 2),
                detected=bool(old and item['rank'] <= 20 and score >= 65))
