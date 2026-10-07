(function(){

/*
 * Template upload
 */
var uploadTpl = `
<div>
    <h3>Upload</h3>
    <h5>Fichiers locaux</h5>
    <table class="table">
        <tr v-for="(file, index) in ufiles">
            <td>
                <button type="button" class="btn btn-xs btn-success" @click="copy($event)" title="Copier"><span class="glyphicon glyphicon-copy"></span></button>
                <code v-html="file"></code>
            </td>
            <td>
                <button type="button" class="btn btn-xs btn-danger" @click="remove(file, index)" title="Supprimer"><span class="glyphicon glyphicon-trash"></span></button>
            </td>
        </tr>
    </table>
    <h5>Ajouter un fichier</h5>
    <div>
        <div style="width: 50%; float: left;">
            <input type="file" id="updve" />
        </div>
        <div>
            <progress style="height: 4px; width: 300px; border: 0; outline: 0" v-if="progress!==null" :value="progress" max="100"></progress>
            <span style="margin-left: 5px; color: #AAA" v-if="progress!==null&&progress<100">Envoi du fichier</span>
            <span style="margin-left: 5px; color: #AAA" v-if="progress==100">Traitement</span>
            <button v-if="progress===null" type="button" class="btn btn-primary" @click="send"><span class="glyphicon glyphicon-send"></span></button>
        </div>
    </div>
</div>
`

/*
 * Directive upload
 */
Vue.component('upload', {
    template: uploadTpl,
    props: ['files', 'pagename'],
    data: function(){
        return {
            ufiles: this.files,
            progress: null,
        };
    },
    methods: {
        copy: function(evt){
            var tgt = evt.currentTarget;
            var cnt = tgt.nextElementSibling;
            var sel = window.getSelection();
            sel.selectAllChildren(cnt);
            document.execCommand('copy');
            sel.empty();
        },
        send: function(){
            var _file = document.getElementById('updve').files[0];
            if(!_file){
                return;
            }
            var formdata = new FormData();
            formdata.append('dir', this.pagename);
            formdata.append('fichier', _file);
            formdata.append('returntype', 'txt');
            var upd_config = {
                onUploadProgress: (evt) => {
                    this.progress = Math.round( (evt.loaded / evt.total) * 100 );
                }
            };
            axios.post('/upload', formdata, upd_config)
                .then(res => {
                    this.files.push(res.data);
                    this.progress = null;
                })
                .catch(res => {
                    console.log(res.error);
                });
        },
        remove: function(filename, index){
            var params = {
                fichier: /\[(.*?)\]/.exec(filename)[1],
                pagename: this.pagename
            };
            axios.delete('/upload', {params: params})
                .then(res => {
                    this.files.splice(index, 1)
                })
                .catch(err => {
                    console.log(res.error);
                });

        }
    }
});


var editortpl = `
<div>
    <div class="toolbox">
        <div class="title">Outils</div>
        <div class="body">
            <button type="button" class="btn btn-default" @click="toggle(1)" title="Édition">
                <span class="glyphicon glyphicon-pencil"></span>
            </button>
            <button type="button" class="btn btn-default" @click="toggle(2)" title="Prévisualisation">
                <span class="glyphicon glyphicon-eye-open"></span>
            </button>
            <button type="button" class="btn btn-default" v-if="addUpload" @click="toggle(3)" title="Fichiers">
                <span class="glyphicon glyphicon-file"></span>
            </button>
            <a class="btn btn-default" target="_blank" href="/doc_intranet" title="Documentation - Aide">
                <span class="glyphicon glyphicon-question-sign"></span>
            </a>
        </div>
    </div>
    <hr />
    <div>
        <textarea v-show="toggle_view==1" class="form-control saisie" :name="name" v-model="editorContent" @keydown.tab.prevent @keyup.tab="fntab($event)"></textarea>
        <div class="previsualisation" v-show="toggle_view==2" v-html="parsedContent"></div>
        <upload v-if="addUpload" v-show="toggle_view==3" :pagename="pagename" :files="files"></upload>
    </div>
</div>
`;

Vue.component('editor', {
    template: editortpl,
    props: ['target', 'name', 'init', 'pagename', 'addUpload'],
    data: function(){
        return {
            name: this.name,
            target: this.target,
            parsedContent: this.init,
            editorContent: this.init,
            pagename: this.pagename,
            toggle_view: 1,
        }
    },
    methods: {
        toggle: function(value){
            this.toggle_view = value;
            this.vModel = this.init;
            if(value==2){
                axios.post(this.target, {content: this.editorContent})
                    .then(res => {
                        this.parsedContent = res.data
                    })
                    .catch(err => {console.log(err)});
            };
        },
        fntab: function(evt){
            var target = evt.currentTarget;
            var pos = target.selectionStart;
            target.value = target.value.substring(0, pos) + "\t" + target.value.substring(pos, target.value.length);
            target.selectionStart = pos + 1;
            target.selectionEnd = pos + 1;
            target.focus();
        }
    }
});

})();

var app = new Vue({
    el: '#editform'
});
