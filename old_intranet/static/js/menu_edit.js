Vue.component('link-input', {
    template: `
        <div class="panel panel-success">
        <label>Lien</label>
        <input type="text" v-model="props.label" placeholder="label" />
        <input type="text" v-model="props.target" placeholder="target" />
        <input type="checkbox" v-model="props.open_ext" /> Ouvrir dans un nouvel onglet
        </div>
        `,
    props: ['props'],
});

Vue.component('group-input', {
    template: `
        <div class="panel panel-warning">
        <label>Groupe</label>
        <input type="text" v-model="props.label" placeholder="label" />
        <button class="btn btn-primary" type="button" @click="toggle_vis">{{vis ? 'Cacher' : 'Voir'}}</button>
        <ul v-show="vis">
            <li v-for="col in props.columns">
                <column-input :props="col"></column-input>
            </li>
            <li>
                <button class="btn btn-info" type="button" @click="addcolumn">ajouter colonne</button>
            </li>
        </ul>
        </div>
        `,
    props: ['props'],
    data: function(){
        return {
            vis: false,
        };
    },
    methods: {
        addcolumn: function(){
            this.props.columns.push([]);
        },
        toggle_vis: function(){
            this.vis = !this.vis;
        }
    }
});

Vue.component('column-input', {
    template: `
        <div class="panel panel-primary">
            <div class="panel-content">
                <ul>
                <li v-for="col, index in props">
                    <div class="row">
                        <div class="col col-lg-10">
                        <link-input v-if="col.type=='link'" :props="col"></link-input>
                        <group-input v-if="col.type=='group'" :props="col"></group-input>
                        </div>
                        <div class="col col-lg-1">
                            <button class="btn btn-danger" type="button" @click="remove(index)">Supprimer</button>
                        </div>
                    </div>
                </li>
                <li>
                    <button class="btn btn-warning" type="button" @click="addgroup">ajouter groupe</button>
                    <button class="btn btn-success" type="button" @click="addlink">ajouter lien</button>
                </li>
                </ul>
            </div>
        </div>
        `,
    props: ['props'],
    methods: {
        addlink: function(){
            this.props.push({type: 'link', label: '', target: '', open_ext: false});
        },
        addgroup: function(){
            this.props.push({type: 'group', label: '', columns: [[]]});
        },
        remove: function(idx){
            this.props.splice(idx, 1);
        }
    }
});

var v = new Vue({
    el: '#menuedit',
    data: {
        links: [],
    },
    mounted: function(){
        axios.get('/static/menu.json').then(res => {
            this.links = res.data;
        });
    },
    methods: {
        save: function(){
            axios.post('/save_menu', this.links)
                .then(
                    function(ret){
                        alert('Menu enregistré !');
                    }
                )
                .catch(
                    function(err){
                        alert('erreur !');
                    }
                );
        }
    }
});
