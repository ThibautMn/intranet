"""
Charge dans la base les capsules informatives rédigées sur le serveur de
développement (instantané du 2026-10-22) et le nombre de passages de chaque niveau.

Usage (depuis backend/) :
    venv/bin/python ../installation/capsules.py [--simulation] [--remplacer]

Les capsules sont recréées dans l'ordre de la liste (positions 1, 2, 3… par
niveau). Si la table capsule n'est pas vide, le script s'arrête, sauf avec
--remplacer, qui SUPPRIME d'abord toutes les capsules existantes. L'avancement
des utilisateurs (capsule_suivi) n'est pas touché : chacun reprend à la
position où il en était.

Tout se fait dans une seule transaction ; --simulation annule à la fin.
"""

import argparse
import os
import sys

# le back est le dossier frère de installation/
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))

from server import db, get_app  # noqa: E402
from modules.capsules.models import Capsule, CapsuleNiveau  # noqa: E402

# {niveau: [capsules dans l'ordre d'affichage]}
CAPSULES = {'nouvel_arrivant': [{'titre': "Bienvenue sur l'intranet",
                      'contenu': "<p>L'intranet regroupe les brèves, les pages des services, "
                                 "l'annuaire et les liens vers les applications internes. Le menu "
                                 'du haut donne accès à toutes les rubriques.</p><p>Cet encart '
                                 'vous informera progressivement sur le fonctionnement du '
                                 'parc.</p>\n',
                      'groupes': [],
                      'active': True,
                      'auteur': 'Thibaut MEAN'},
                     {'titre': 'Le guide du nouvel arrivant',
                      'contenu': "<p>Un dépliant d'accueil plein d'informations pratiques et un "
                                 "guide très complet pour s'installer autour de Florac vous "
                                 'attendent sur la page <a href="/pnc_nouvel_arrivant">En arrivant '
                                 'au Parc</a>.</p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Trouver un contact en lien avec le PNC',
                      'contenu': "<p>L'<strong>annuaire</strong>, en haut de la colonne de gauche, "
                                 'retrouve un agent, une entreprise ou une commune. Combinez '
                                 'plusieurs critères pour voir les personnes communes.</p><p>Tous '
                                 'les contacts nécessaire y sont enregistrés</p>\n',
                      'groupes': [],
                      'active': True,
                      'auteur': 'Thibaut MEAN'},
                     {'titre': 'Chercher une information',
                      'contenu': '<p>La recherche du bandeau parcourt toutes les pages et brèves, '
                                 'sans tenir compte des accents ni des majuscules. Vous trouverez '
                                 'rapidement ce que vous recherchez.</p>\n',
                      'groupes': [],
                      'active': True,
                      'auteur': 'Thibaut MEAN'},
                     {'titre': 'Les sigles à connaître',
                      'contenu': '<p>Petit lexique des sigles que vous croiserez souvent '
                                 ":</p><ul><li><p><strong>EP PNC</strong> : l'établissement public "
                                 'du Parc national des Cévennes ; <strong>OFB</strong> : Office '
                                 'français de la biodiversité ; <strong>MTE</strong> : ministère '
                                 'de la Transition écologique, notre ministère de '
                                 'tutelle.</p></li><li><p><strong>SG</strong> : Secrétariat '
                                 'général ; <strong>SCVT</strong> : service Connaissance &amp; '
                                 'Veille du Territoire ; <strong>SAS</strong> : service Accueil '
                                 '&amp; Sensibilisation ; <strong>SDD</strong> : service '
                                 'Développement Durable.</p></li><li><p><strong>CODIR</strong> : '
                                 'comité de direction ; <strong>CA</strong> : conseil '
                                 "d'administration ; <strong>CESC</strong> : conseil économique, "
                                 'social et culturel.</p></li><li><p><strong>CSA</strong> : comité '
                                 "social d'administration ; <strong>FSSSCT</strong> : sa formation "
                                 'spécialisée santé, sécurité et conditions de travail (ex-CHSCT) '
                                 '; <strong>SST</strong> : santé et sécurité au '
                                 'travail.</p></li><li><p><strong>ARTT</strong> : aménagement et '
                                 'réduction du temps de travail ; <strong>OM</strong> : ordre de '
                                 "mission ; <strong>CREP</strong> : compte rendu d'entretien "
                                 'professionnel.</p></li><li><p><strong>ENSAP</strong> : espace '
                                 "numérique sécurisé de l'agent public (paie, retraite) ; "
                                 '<strong>PSC</strong> : protection sociale complémentaire (la '
                                 'mutuelle) ; <strong>SRIAS</strong> : section régionale '
                                 "interministérielle d'action sociale.</p></li></ul>\n",
                      'groupes': [],
                      'active': True,
                      'auteur': 'Thibaut MEAN'},
                     {'titre': 'Le Parc en quelques chiffres',
                      'contenu': "<p>Un cœur protégé de 937 km², une aire d'adhésion de près de 3 "
                                 '000 km² et 113 communes adhérentes en Lozère, dans le Gard et '
                                 "aux confins de l'Ardèche. Le territoire est à la fois Parc "
                                 'national, Réserve de biosphère et Bien du patrimoine mondial, et '
                                 "c'est la plus grande réserve internationale de ciel étoilé "
                                 'd\'Europe. <a href="/pnc_presentation">Présentation du '
                                 'PNC</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Info sur les services: La direction',
                      'contenu': '<p>Le directeur et le directeur adjoint, épaulés par '
                                 "l'assistante de direction, pilotent l'établissement sous "
                                 "l'autorité du conseil d'administration. Avec les délégués "
                                 'territoriaux et les chefs de service, ils forment le '
                                 '<strong>CODIR</strong> (codir@cevennes-parcnational.fr), dont '
                                 'les <a href="/codir">comptes rendus</a> sont publiés sur '
                                 "l'intranet.</p>\n",
                      'groupes': [],
                      'active': True,
                      'auteur': 'Thibaut MEAN'},
                     {'titre': 'Info sur les services: Le Secrétariat général (SG)',
                      'contenu': '<p>Le SG fait tourner la maison : ressources humaines (paie, '
                                 'congés, formation, carrière), budget et comptabilité, achats '
                                 'publics, régie, gestion du patrimoine immobilier, informatique '
                                 "et réseau, et la régie technique. C'est votre interlocuteur pour "
                                 'toutes les démarches administratives. Liste de diffusion : '
                                 'sg.pnc@cevennes-parcnational.fr. <a '
                                 'href="/formulaires">Formulaires administratifs</a></p>\n',
                      'groupes': [],
                      'active': True,
                      'auteur': 'Thibaut MEAN'},
                     {'titre': 'Info sur les services: Le service Connaissance & Veille du '
                               'Territoire (SCVT)',
                      'contenu': '<p>Le SCVT connaît et suit le patrimoine naturel : chargés de '
                                 'mission flore, faune, biodiversité et Natura 2000, systèmes '
                                 "d'information et SIG (cartographie, GeoNature). Il anime les "
                                 'équipes connaissance et veille du territoire (gardes-moniteurs) '
                                 'des massifs. Liste de diffusion : '
                                 'scvt.pnc@cevennes-parcnational.fr. <a href="/docscvt">Les '
                                 'documentations du SCVT</a></p>\n',
                      'groupes': [],
                      'active': True,
                      'auteur': 'Thibaut MEAN'},
                     {'titre': 'Info sur les services: Le service Développement Durable (SDD)',
                      'contenu': '<p>Le SDD accompagne les acteurs du territoire, en trois pôles : '
                                 'agri-environnement et eau (agropastoralisme, techniciens '
                                 'agri-environnement), architecture, urbanisme et paysages (avec '
                                 'les travaux et les bâtiments), forêt et chasse. On y trouve '
                                 'aussi la transition énergétique. Liste de diffusion : '
                                 'sdd.pnc@cevennes-parcnational.fr.</p>\n',
                      'groupes': [],
                      'active': True,
                      'auteur': 'Thibaut MEAN'},
                     {'titre': 'Info sur les services: Le service Accueil & Sensibilisation (SAS)',
                      'contenu': '<p>Le SAS fait découvrir le Parc au public : accueil et '
                                 'signalétique, tourisme durable, valorisation des patrimoines, '
                                 'éditions, documentation, service éducatif (avec des enseignants '
                                 'mis à disposition en Lozère et dans le Gard) et le pôle '
                                 'communication (presse, relations publiques, graphisme). Liste de '
                                 'diffusion : sas.pnc@cevennes-parcnational.fr.</p>\n',
                      'groupes': [],
                      'active': True,
                      'auteur': 'Thibaut MEAN'},
                     {'titre': 'Les cinq massifs',
                      'contenu': '<p>Le territoire est découpé en cinq massifs : Aigoual, '
                                 'Causses-Gorges, Mont-Lozère, Piémont cévenol et Vallées '
                                 'cévenoles. Chacun a son délégué territorial et, pour la plupart, '
                                 'une équipe de gardes-moniteurs et de techniciens, au plus près '
                                 'des habitants et du terrain. <a '
                                 'href="/pnc_organigramme">Organigramme</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Qui fait quoi ?',
                      'contenu': '<p>L\'<a href="/pnc_organigramme">organigramme</a> et le <a '
                                 'href="/pnc_trombino">trombinoscope</a> vous aident à mettre un '
                                 'nom et un visage sur chaque service.</p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Vos identifiants',
                      'contenu': "<p>Depuis 2022, votre nom d'utilisateur est "
                                 '<strong>prenom.nom</strong> (sans accents). Le même identifiant '
                                 'et le même mot de passe servent pour votre ordinateur, '
                                 "l'intranet, Tizoutis, la GED, les dossiers partagés et l'espace "
                                 "Échange : changer le mot de passe de l'ordinateur le change "
                                 'partout. <a href="/doc_identifiants_informatiques">Identifiants '
                                 'et mots de passe</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Où enregistrer vos documents',
                      'contenu': '<p>Le lecteur <strong>P: Siège</strong> contient un dossier par '
                                 'service (modifiable par le service, lisible par tous) ; le '
                                 'lecteur <strong>S:</strong> est votre dossier personnel. Ce qui '
                                 "reste sur le disque du portable n'est accessible que depuis "
                                 'celui-ci et disparaît avec lui. <a '
                                 'href="/doc_utilisateur_info">Documentation informatique</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Le dossier « partage »',
                      'contenu': '<p>Sur le lecteur P:, le dossier <em>partage</em> est ouvert à '
                                 "tous pour s'échanger des fichiers entre services. Attention : "
                                 '<em>Hebdo</em> est vidé chaque week-end et <em>Mensuel</em> le '
                                 '1er de chaque mois. <a href="/docinfo_bases">Documentation '
                                 'informatique - Bases</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Réserver un véhicule ou une salle',
                      'contenu': '<p>Véhicules, salles et matériels se réservent dans '
                                 "l'application <strong>Réservations</strong>, dans les "
                                 'applications internes du menu. <a href="/docinfo_apps">Les '
                                 'applications internes</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Votre mutuelle : Alan',
                      'contenu': '<p>La complémentaire santé des agents est collective et à '
                                 'adhésion obligatoire, gérée par Alan. À votre arrivée, Alan vous '
                                 "écrit sur votre adresse personnelle pour l'affiliation ou une "
                                 'demande de dispense. <a href="/mutuelle">Protection sociale '
                                 'complémentaire</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Vos bulletins de paie',
                      'contenu': '<p>Depuis janvier 2025, les bulletins de paie sont '
                                 "dématérialisés sur l'ENSAP, l'espace numérique sécurisé de "
                                 'l\'agent public. <a href="/ensap">Créer son espace ENSAP</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Choisir son option ARTT',
                      'contenu': "<p>Un formulaire de choix d'option ARTT est prévu pour les "
                                 'nouveaux arrivants, avec le tableau des différentes options. <a '
                                 'href="/temps_partiel">Congés et temps de travail</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Déjeuner à Florac',
                      'contenu': "<p>Les agents peuvent déjeuner au restaurant de l'Institut Agro "
                                 ': inscription la veille avant 14 h 30, et la participation du '
                                 'Parc au repas vous est ensuite reversée. <a '
                                 'href="/restaurant_administratif">Restaurant '
                                 'administratif</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Se loger à Florac',
                      'contenu': '<p>Le Parc dispose de chambres individuelles à la Grézotière '
                                 'bleue, à Florac, destinées surtout aux stagiaires et aux agents. '
                                 '<a href="/logement">Logements de l’EP PNC</a></p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None},
                     {'titre': 'Des documents aux couleurs du Parc',
                      'contenu': '<p>Courriers, notes et diaporamas : les modèles conformes à la '
                                 'charte graphique (MS Office et LibreOffice), le logo et la frise '
                                 'de logos sont dans les <a href="/docmod">modèles de '
                                 'documents</a>.</p>',
                      'groupes': [],
                      'active': True,
                      'auteur': None}],
 'agent': [{'titre': 'Publier une brève',
            'contenu': "<p>Tout agent connecté peut publier une brève sur l'accueil avec le bouton "
                       '<em>Ajouter une brève</em>. Restez court : un titre clair et quelques '
                       'lignes suffisent.</p>\n',
            'groupes': [],
            'active': True,
            'auteur': 'Capsule factice'},
           {'titre': 'Retrouver vos pages',
            'contenu': '<p>L\'icône <i class="pi pi-file"></i> du menu du haut liste les pages que '
                       'vous avez créées ou modifiées.</p>\n',
            'groupes': [],
            'active': True,
            'auteur': 'Capsule factice'},
           {'titre': 'Vos applications personnelles',
            'contenu': "<p>Dans la colonne de droite de l'accueil, la bande <strong>Applications "
                       'personnelles</strong> rassemble vos propres raccourcis, visibles de vous '
                       'seul. Pour la composer, cliquez sur l\'icône <i class="pi '
                       'pi-sliders-h"></i> <em>Modifier le menu</em> du menu du haut, onglet '
                       '<em>Applications personnelles</em> : ajoutez une application (nom, '
                       "adresse, et si vous voulez une icône, une description et le lien d'une "
                       'notice), rangez-les avec les flèches, puis enregistrez.</p><p>Certaines '
                       'applications utiles y sont ajoutées pour vous par défaut : si vous en '
                       'retirez une, elle ne reviendra pas.</p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Vos photos en bannière',
            'contenu': "<p>La photo en haut de chaque page de l'intranet change tous les jours : "
                       'elle est tirée au hasard parmi les bannières proposées par les agents. '
                       "C'est l'occasion de montrer à tous les collègues un beau paysage, une "
                       'espèce croisée sur le terrain ou un moment de vie du Parc.</p><p>Pour '
                       'proposer la vôtre, cliquez sur l\'icône <i class="pi pi-sliders-h"></i> '
                       '<em>Modifier le menu</em> du menu du haut, onglet <em>Bannières</em>, puis '
                       "<em>Ajouter une bannière</em>. Choisissez une photo en paysage, large d'au "
                       "moins 1 920 pixels, dont vous êtes l'auteur ou que vous avez le droit de "
                       "diffuser ; le curseur <em>Cadrage</em> règle la partie de l'image gardée "
                       'dans le bandeau. Tout est enregistré automatiquement.</p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Mots de passe',
            'contenu': '<p>Le mot de passe des applications du Parc (intranet, Échange, Tizoutis, '
                       'GED…) est généralement le même que celui qui vous a été donné avec votre '
                       'ordinateur de travail.</p><p>Pour tous les autres, il est conseillé '
                       "d'installer <strong>KeePass</strong>, un gestionnaire de mots de passe : "
                       'il les range dans un coffre-fort chiffré, sur votre poste, que vous ouvrez '
                       'avec un seul mot de passe maître, le seul à retenir. Il peut aussi créer '
                       'des mots de passe solides et les remplir à votre place. Le service '
                       "informatique peut vous aider à l'installer.</p>",
            'groupes': [],
            'active': True,
            'auteur': 'Thibaut MEAN'},
           {'titre': 'Sauvegardes',
            'contenu': '<p>Les fichiers du dossier partagé sont sauvegardés chaque nuit ; ceux du '
                       'bureau de votre poste ne le sont pas.</p>\n',
            'groupes': ['si'],
            'active': True,
            'auteur': 'Capsule factice'},
           {'titre': 'Ordres de mission',
            'contenu': '<p>Un déplacement hors de la résidence administrative nécessite un ordre '
                       'de mission signé <strong>avant</strong> le départ.</p>\n',
            'groupes': [],
            'active': True,
            'auteur': 'Capsule factice'},
           {'titre': 'Travailler à distance',
            'contenu': '<p>OpenVPN relie votre ordinateur au réseau du Parc depuis chez vous, '
                       'lecteurs compris. Il se configure <strong>au bureau</strong>, mais ne '
                       "s'utilise qu'<strong>en dehors</strong> du réseau du Parc. <a "
                       'href="/tuto_config_openvpn">Configurer OpenVPN</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Frais de déplacement : tout dans FRED',
            'contenu': '<p>Ordres de mission ponctuels et notes de frais se saisissent directement '
                       'dans FRED. Avec un ordre de mission permanent, une seule note de frais par '
                       'trimestre : préparez-la en brouillon au fil des déplacements. <a '
                       'href="/logiciel_frais_deplacement">Mode d’emploi FRED</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Accident du travail : 24 heures',
            'contenu': "<p>Une déclaration d'accident du travail ou de trajet est à transmettre au "
                       'SG dans les 24 heures. Le formulaire et la marche à suivre sont sur la '
                       'page <a href="/hygiene_securite">Santé et sécurité au travail</a>.</p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Organiser une visio',
            'contenu': '<p>Depuis avril 2026, la solution à privilégier est '
                       "<strong>VISIO</strong>, le service de l'État (DINUM) : un navigateur et un "
                       'compte ProConnect suffisent. <a '
                       'href="/visioconference">Visioconférence</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': "Échange, plus qu'un stockage",
            'contenu': "<p>L'espace Échange permet de partager et de coéditer des documents, mais "
                       'aussi de faire des sondages, des formulaires et de suivre un projet en '
                       'tableau Kanban. <a href="/doc_echange">Tutoriel Échange</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': "S'inscrire à une formation du ministère",
            'contenu': '<p>Les formations du ministère passent par la plateforme OUPS, accessible '
                       'seulement depuis le réseau du Parc et avec un compte Cerbère. Indiquez '
                       'sg.rh@cevennes-parcnational.fr comme correspondant formation. <a '
                       'href="/formation">Formations</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Vos référentes égalité et VSST',
            'contenu': '<p>Amandine et Juliette sont les référentes égalité femmes-hommes et '
                       'violences sexistes et sexuelles au travail (VSST). Pour les contacter : <a '
                       'href="mailto:egalite@cevennes-parcnational.fr">egalite@cevennes-parcnational.fr</a>.</p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Lutte contre les discriminations',
            'contenu': '<p>Le Parc a un référent « lutte contre les discriminations et les haines '
                       '», joignable par téléphone ou par mail. <a href="/diversite">Ses '
                       'coordonnées</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Une aide en cas de coup dur',
            'contenu': '<p>Face à une difficulté financière grave et ponctuelle, le Parc peut '
                       'accorder une aide matérielle exceptionnelle, non remboursable. Le dossier '
                       "passe par l'assistant·e de service social. <a "
                       'href="/service_social">Service social</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'À quelles aides avez-vous droit ?',
            'contenu': '<p>Le simulateur de la fonction publique teste votre éligibilité aux '
                       "prestations d'action sociale interministérielles (CESU, chèques-vacances, "
                       'aide à l\'installation…). <a href="/action_sociale">Prestations '
                       'sociales</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Le code 223',
            'contenu': '<p>Pour vous inscrire aux offres de la SRIAS Occitanie (billetteries, '
                       'séjours, colonies), le code ministère à indiquer est <strong>223</strong>. '
                       '<a href="/billetterie">Billetteries et activités</a> · <a '
                       'href="/sejours_enfants">Séjours et colonies</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Données personnelles',
            'contenu': '<p>Un nouveau projet traite des données personnelles ? Il doit figurer au '
                       'registre des traitements : signalez-le au délégué à la protection des '
                       'données. <a href="/doc_rgpd">Protection des données</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Pensez formats ouverts',
            'contenu': '<p>Un document en format ouvert (ODT, PDF…) reste lisible par vos '
                       'partenaires et dans trente ans, quel que soit le logiciel. <a '
                       'href="/essentiel_rgi">Le référentiel d’interopérabilité</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Un mail douteux ?',
            'contenu': "<p>L'antivirus ne détecte pas tout. Au moindre doute sur un e-mail ou une "
                       "pièce jointe, n'ouvrez rien et contactez le service informatique. <a "
                       'href="/docinfo_bases">Les bases</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Ménager sa batterie',
            'contenu': '<p>Gardez votre portable branché le plus souvent possible et évitez de '
                       'descendre sous 20 % de charge. Le conseil vaut aussi pour le téléphone. <a '
                       'href="/docinfo_bases">Les bases</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Installer un logiciel',
            'contenu': '<p>Un logiciel supplémentaire ne peut être installé que par le service '
                       'informatique, après validation. <a href="/docinfo_bases">Les bases</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Des chemins pas trop longs',
            'contenu': '<p>Windows limite un nom de fichier à environ 250 caractères, <em>dossiers '
                       'compris</em>. Évitez les arborescences trop profondes, et respectez les '
                       'règles de nommage des lecteurs communs. <a '
                       'href="/doc_utilisateur_info">Documentation informatique</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Alléger le lecteur P:',
            'contenu': '<p>Les documents des dossiers clos ont leur place sur le lecteur '
                       '<strong>Z: Archives</strong>, et photos, sons et vidéos sur le lecteur '
                       '<strong>V: Multimédia</strong>. <a '
                       'href="/doc_utilisateur_info">Documentation informatique</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Virtualia depuis un massif',
            'contenu': '<p>Pour accéder à Virtualia et au RIE depuis un massif, Firefox doit '
                       'utiliser la configuration automatique du proxy. <a '
                       'href="/tuto_config_proxy">La marche à suivre</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Droit à la déconnexion',
            'contenu': '<p>La charte des temps fixe le droit à la déconnexion des agents du Parc. '
                       '<a href="/temps_partiel">Congés et temps de travail</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Préparer sa retraite',
            'contenu': "<p>Fonctionnaires du ministère : la demande de départ se fait sur l'ENSAP. "
                       "Contractuels : l'Assurance retraite et l'Ircantec sont vos interlocuteurs. "
                       'Anticipez ! <a href="/retraite">Vos démarches pour la retraite</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Webinaires santé',
            'contenu': '<p>Santé mentale, sommeil, alimentation, parcours de soins : les replays '
                       'des webinaires santé et prévention sont en ligne. <a '
                       'href="/prevention">Prévention</a></p>',
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Les décisions de la direction',
            'contenu': '<p>Les comptes rendus du <a href="/codir">CODIR</a> et les <a '
                       'href="/pnc_notes_de_service">notes de service</a> sont publiés sur '
                       "l'intranet.</p>",
            'groupes': [],
            'active': True,
            'auteur': None},
           {'titre': 'Le calendrier des instances',
            'contenu': "<p>Bureau, conseil d'administration, conseil scientifique… les dates de "
                       'l\'année sont sur l\'<a href="/agenda">agenda des instances</a>.</p>',
            'groupes': [],
            'active': True,
            'auteur': None}]}

# {niveau: nombre de passages} (-1 sans fin, 0 niveau désactivé)
NB_CYCLES = {'agent': 2, 'nouvel_arrivant': 2}


def main():
    parser = argparse.ArgumentParser(description="Charge les capsules informatives")
    parser.add_argument("--simulation", action="store_true", help="n'enregistre rien")
    parser.add_argument("--remplacer", action="store_true",
                        help="supprime d'abord les capsules existantes")
    args = parser.parse_args()

    app = get_app()
    with app.app_context():
        existantes = db.session.scalar(db.select(db.func.count()).select_from(Capsule))
        if existantes and not args.remplacer:
            sys.exit(f"{existantes} capsules déjà en base : relancer avec --remplacer pour les remplacer")
        if existantes:
            db.session.execute(db.delete(Capsule))
            print(f"{existantes} capsules supprimées")

        for niveau, capsules in CAPSULES.items():
            for position, capsule in enumerate(capsules, start=1):
                db.session.add(Capsule(niveau=niveau, position=position, **capsule))
            print(f"{niveau} : {len(capsules)} capsules")

        for niveau, nb_cycles in NB_CYCLES.items():
            db.session.merge(CapsuleNiveau(niveau=niveau, nb_cycles=nb_cycles))
        print(f"passages : {NB_CYCLES}")

        if args.simulation:
            db.session.rollback()
            print("simulation : rien n'a été enregistré")
        else:
            db.session.commit()


if __name__ == "__main__":
    main()
