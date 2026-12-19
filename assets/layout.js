
window.dash_clientside = Object.assign({}, window.dash_clientside, {
    graphe: {
        layout: function (id) {
            var cy = document.getElementById(id)._cyreg.cy;
            cy.layout({
                name: "cose",
                animate: false,
                idealEdgeLength: function (edge) { return edge.data("length") *1.5 ; },
                edgeElasticity: function (edge) { return 200; },
                nodeRepulsion: function () { return 400000; },
            }).run();
            return window.dash_clientside.no_update;
        }
    }
});