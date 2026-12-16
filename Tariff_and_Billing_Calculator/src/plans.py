"""Plan classes."""

PLANS = {
    "Basic": (1000, 10000, 100, 100),
    "Plus":  (1500, 15000, 150, 150),
    "Max":   (2000, 20000, 200, 200),
}

class Plan:
    def __init__(self, name):
            if name not in PLANS:
                raise ValueError (f"Unknown Plan: {name}")
            monthly_fee, limit_data, limit_sms, limit_mins = PLANS[name]
            self.name = name
            self.monthly_fee = monthly_fee
            self.limit_data = limit_data
            self.limit_sms = limit_sms
            self.limit_mins = limit_mins
        
    def charge(self, usage):
        """Return the total charge for a usage dict. Subclasses add extra charges."""
        res = {"base_fee": self.monthly_fee, "total": self.monthly_fee, "extra_data" : 0, "extra_sms" : 0, "extra_min" : 0, "late" : False}
        dt = self.limit_data - usage["data_mb"]
        sms = self.limit_sms - usage["sms_count"]
        mins = self.limit_mins - usage["call_minutes"]

        if dt < 0:
                res["extra_data"] = -1 * dt
                res["total"] += 0.01 * res ["extra_data"]
        if sms < 0:
                res["extra_sms"] = -1 * sms
                res["total"] += 0.01 * res ["extra_sms"]
        if mins < 0:
                res["extra_min"] = -1 * mins
                res["total"] += 0.01 * res ["extra_min"]
        return res

class Prepaid(Plan):
    def __init__(self, name):
        super().__init__(name)

    def charge(self, usage):
        return super().charge(usage)
    
class Postpaid(Plan):
    def __init__(self, name):
        super().__init__(name)

    def charge(self, usage):
        res = super().charge(usage)
        res["total"] += 100
        res["late"] = True
        return res