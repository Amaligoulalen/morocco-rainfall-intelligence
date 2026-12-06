"""Optional small, single-threaded PyTorch sequence experiment."""

from copy import deepcopy
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler


def gru(
    features: pd.DataFrame, target: pd.Series, labels: pd.Series, c: dict
) -> np.ndarray:
    """Fit seven-day sequences ending with the target date's lagged features."""
    import torch
    from torch import nn

    torch.set_num_threads(1)
    torch.manual_seed(c["seed"])
    dates = labels.index
    scaler = StandardScaler().fit(features.loc[labels.index[labels == "train"]])
    values = scaler.transform(features)
    windows = np.stack(
        [values[i - 6 : i + 1] for i in features.index.get_indexer(dates)]
    )
    if not np.isfinite(windows).all():
        raise ValueError("Missing sequence values")
    x = torch.tensor(windows, dtype=torch.float32)
    y = torch.tensor(target.loc[dates].values, dtype=torch.float32)
    tr = torch.tensor((labels == "train").values)
    val = torch.tensor((labels == "validation").values)

    class RainGRU(nn.Module):
        def __init__(self):
            super().__init__()
            self.encoder = nn.GRU(x.shape[-1], 16, batch_first=True)
            self.head = nn.Sequential(nn.Linear(16, 1), nn.Softplus())

        def forward(self, batch):
            _, hidden = self.encoder(batch)
            return self.head(hidden[-1]).squeeze(-1)

    model = RainGRU()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.005)
    best, best_epoch, weights = float("inf"), 0, None
    for epoch in range(1, 61):
        model.train()
        for a, b in zip(x[tr].split(32), y[tr].split(32)):
            optimizer.zero_grad()
            loss = nn.functional.smooth_l1_loss(model(a), b)
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            mae = (model(x[val]) - y[val]).abs().mean().item()
        if mae < best:
            best, best_epoch, weights = mae, epoch, deepcopy(model.state_dict())
        if epoch - best_epoch >= 7:
            break
    if weights is None:
        raise ValueError("No finite validation loss")
    model.load_state_dict(weights)
    torch.save(
        dict(
            weights=weights,
            epoch=best_epoch,
            validation_mae=best,
            window=7,
            hidden=16,
            mean=scaler.mean_.tolist(),
            scale=scaler.scale_.tolist(),
            features=list(features),
        ),
        c["models"] / "gru.pt",
    )
    with torch.no_grad():
        return model(x[~tr]).numpy()
