# PDF sombre

Transforme un sujet ou un bootstrap Epitech en PDF **mode sombre**, pour ne plus se brûler les yeux.

- Le texte reste du texte : il est toujours sélectionnable, et la recherche marche.
- Les couvertures bleues ne changent pas. Les blocs Terminal, les encadrés, les tableaux et le code sont adaptés.
- Tout se passe sur ta machine : aucun fichier n'est envoyé où que ce soit.

## Installation

Linux avec GNOME (Ubuntu 24.04 ou plus, Fedora 39 ou plus) :

```sh
git clone https://github.com/MehdiT64/PDF-Sombre.git
cd PDF-Sombre
bash install.sh
```

Sans git : *Code* → *Download ZIP*, décompresse, puis `bash install.sh` dans le dossier.

Pour mettre à jour : `git pull` puis `bash install.sh`.

Pas besoin de `sudo`. Tout est installé dans `~/.local`.
Sur Ubuntu, si l'installation te demande `python3-venv` : `sudo apt install python3-venv`, puis relance `bash install.sh`.

## Utilisation

**L'app** : cherche « PDF sombre » dans tes applications (touche Super), puis glisse tes PDF dans la fenêtre.
Le fichier `nom_dark.pdf` est créé à côté de l'original.
Tu peux aussi faire clic droit sur un PDF → *Ouvrir avec* → *PDF sombre*.

**En ligne de commande** :

```sh
pdf-dark sujet.pdf                  # crée sujet_dark.pdf
pdf-dark *.pdf                      # plusieurs d'un coup
pdf-dark sujet.pdf -o sortie.pdf    # choisir le nom
pdf-dark --force sujet.pdf          # remplace un _dark.pdf existant
```

## Limites

Le script est réglé sur le gabarit des PDF Epitech. Un PDF d'une autre source sera quand même converti, mais le rendu peut être moins propre.

## Désinstallation

```sh
bash uninstall.sh
```

## Licence

[MIT](LICENSE) : tu peux utiliser, modifier et redistribuer ce code librement, en gardant la mention de licence.
