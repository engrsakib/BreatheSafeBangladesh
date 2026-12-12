from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def regression_metrics(y_true, y_pred) -> dict[str, float]:
    return {"mae": float(mean_absolute_error(y_true, y_pred)), "rmse": float(mean_squared_error(y_true, y_pred) ** .5), "r2": float(r2_score(y_true, y_pred))}
