% data_processing/rules.pl


has_category(Categories, Category) :-
    member(Category, Categories).


find_traits_for_snp(SNP, Trait, PValue) :-
    association(_, SNP, _, Trait, PValue).


find_snps_for_trait(Trait, SNP, PValue) :-
    association(_, SNP, _, Trait, PValue).

find_snps_for_trait_in_category(Trait, Category, SNP, PValue) :-
    association(_, SNP, Categories, Trait, PValue),
    has_category(Categories, Category).


is_significant(PValueLog, Threshold) :-
    number(PValueLog), 
    PValueLog < Threshold.