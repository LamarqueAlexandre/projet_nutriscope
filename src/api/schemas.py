from pydantic import BaseModel, Field


class Produit(BaseModel):
    code: str = Field(description="Code-barres", examples=["0000112302660"])
    nom: str | None = Field(description="Nom du produit", examples=["Soupe potiron et kiri"])
    marque: str | None = Field(description="Marque(s)", examples=["Liebig"])
    kcal: float = Field(description="Énergie en kcal pour 100 g", examples=[38.3])
    sucres: float = Field(description="Sucres en g pour 100 g", examples=[2.0])
    sel: float = Field(description="Sel en g pour 100 g", examples=[0.74])
    fibres: float | None = Field(description="Fibres en g pour 100 g", examples=[0.8])


class Score(BaseModel):
    code: str = Field(description="Code-barres", examples=["0000112302660"])
    score: int = Field(description="Score Nutri-Score (plus bas = meilleur)", examples=[3])
    lettre: str = Field(description="Lettre Nutri-Score, de A à E", examples=["C"])


class Substitut(Score):
    nom: str | None = Field(description="Nom du produit", examples=["Soupe de légumes"])


class QuestionEntree(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=500,
        description="Question posée à l'assistant",
        examples=["Le coca, est-ce un bon produit ?"],
    )


class ReponseSortie(BaseModel):
    reponse: str = Field(
        description="Réponse de l'assistant",
        examples=["Le coca a un Nutri-Score E."],
    )
