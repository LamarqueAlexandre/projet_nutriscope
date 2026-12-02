# ADR 0002 — Streamlit pour l'application de démonstration

- **Date** : 2026-12-02
- **Statut** : Accepté
- **TP** : 24

## Contexte

On a besoin d'une application front (ce que verront les utilisateurs) qui communique avec notre API. Cette application sera le point d'entrée pour scanner un produit, avoir des informations sur le produit, son score expliqué de manière simple et compréhensible, avoir le score ou une prédiction du score, des alternatives plus saines, et un assistant conversationnel. 

## Options étudiées

1. Streamlit
2. Frameworks front : VueJS, React, Angular

## Décision et justification

C'est l'option Streamlit qui est retenue, car on fait tout en python, et les contraintes de temps et de maîtrise d'un framework ne nous permettent pas de choisir l'option 2.

## Conséquences

**Ce que ça apporte**
- Facilité d'utilisation
- Une documentation claire
- Rapide à mettre en place

**Ce que ça coûte / ce qu'on accepte**
- Pas de scan caméra sans dépendance supplémentaire
- La carte entièrement cliquable a demandé du CSS injecté
- Le contrôle de la mise en page sur mobile est limité.

**Dans quel cas on reviendrait sur cette décision**
- Une fois la V1 validée, si on veut une vraie application mobile.
OU
- Si les cas d'utilisations sont plus complexes que ce qu'on pensait.
