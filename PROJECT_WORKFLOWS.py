                #               ┌──────────────────────┐
                #               │         USER         │
                #               │                      │
                #               │ "Which supplier for │
                #               │  10,000 athletic     │
                #               │       shoes?"        │
                #               └──────────┬───────────┘
                #                          │
                #                          ▼
                #               ┌──────────────────────┐
                #               │ REQUIREMENT PARSER     │
                #               │        NODE            │
                #               │                        │
                #               │ Product = Athletic     │
                #               │           Shoes        │
                #               │ Quantity = 10,000      │
                #               │ Max Lead Time=optional │
                #               │ ISO Required =optional │
                #               │Max Defect Rate=optional│
                #               └──────────┬───────────-- ┘
                #                          │
                #                          ▼
                #               ┌──────────────────────┐
                #               │ VALIDATE REQUIREMENTS│
                #               │        NODE          │
                #               └──────────┬───────────┘
                #                          │
                #               ┌──────────┴──────────┐
                #               │                     │
                #          MISSING                  COMPLETE
                #               │                     │
                #               ▼                     ▼
                #    ┌─────────────────┐    ┌──────────────────────┐
                #    │    ASK USER     │    │ SUPPLIER RETRIEVAL   │
                #    │      NODE       │    │        NODE          │
                #    │                 │    │                      │
                #    │ "Please provide │    │ Retrieve ALL        │
                #    │ max lead time." │    │ suppliers from       │
                #    └────────┬────────┘    │ PostgreSQL           │
                #             │             └──────────┬───────────┘
                #             ▼                        │
                #        USER RESPONSE                 │
                #             │                        │
                #             └────────────────────────┘
                #                      │
                #                      ▼
                #            REQUIREMENT PARSER
                #               (again)
                
            #                   SUPPLIER RETRIEVAL
            #                           │
            #                           ▼
            #                ┌─────────────────────┐
            #                │  ALL SUPPLIERS      │
            #                │                     │
            #                │ A, B, C, D, E ...   │
            #                └──────────┬──────────┘
            #                           │
            #                           ▼
            #                ┌─────────────────────┐
            #                │ CONSTRAINT CHECKER  │
            #                │        NODE         │
            #                │                     │
            #                │ Check EVERY         │
            #                │ supplier against    │
            #                │ mandatory           │
            #                │ requirements        │
            #                └──────────┬──────────┘
            #                           │
            #         ┌─────────────────┴─────────────────┐
            #         │                                   │
            #         ▼                                   ▼
            #  ┌──────────────┐                    ┌──────────────┐
            #  │   ELIGIBLE   │                    │   REJECTED   │
            #  │              │                    │              │
            #  │ Supplier A   │                    │ Supplier C   │
            #  │ Supplier B   │                    │ Supplier D   │
            #  └──────┬───────┘                    └──────┬───────┘
            #         │                                   │
            #         ▼                                   ▼
            #  ┌──────────────┐                    ┌────────────────┐
            #  │   RANKING    │                    │ REJECTION      │
            #  │     NODE     │                    │ REASON NODE    │
            #  │              │                    │                │
            #  │ Rank only    │                    │ Explain which  │
            #  │ eligible     │                    │ constraint(s)  │
            #  │ suppliers    │                    │ failed         │
            #  └──────┬───────┘                    └──────┬─────────┘
            #         │                                   │
            #         └─────────────────┬─────────────────┘
            #                           │
            #                           ▼
            #                ┌─────────────────────┐
            #                │  HYBRID RETRIEVAL   │
            #                │        NODE         │
            #                │                     │
            #                │ ┌───────┐ ┌───────┐ │
            #                │ │ BM25  │ │Pinecone│ │
            #                │ └───┬───┘ └───┬───┘ │
            #                │     └────┬────┘      │
            #                │          ▼           │
            #                │         RRF          │
            #                │          │            │
            #                │          ▼            │
            #                │       Reranker        │
            #                └──────────┬────────────┘
            #                           │
            #                           ▼
            #                ┌─────────────────────┐
            #                │   EVIDENCE CHECK    │
            #                │        NODE         │
            #                │                     │
            #                │ Verify supporting   │
            #                │ evidence, conflicts │
            #                │ and missing data    │
            #                └──────────┬──────────┘
            #                           │
            #                           ▼
            #                ┌─────────────────────┐
            #                │  LLM EXPLANATION    │
            #                │        NODE         │
            #                │                     │
            #                │ Generate grounded   │
            #                │ explanation using   │
            #                │ retrieved evidence │
            #                └──────────┬──────────┘
            #                           │
            #                           ▼
            #                ┌─────────────────────┐
            #                │   RECOMMENDATION    │
            #                │        NODE         │
            #                │                     │
            #                │ Best supplier       │
            #                │ + ranking           │
            #                │ + reasons           │
            #                │ + evidence          │
            #                │ + risks/conflicts   │
            #                └──────────┬──────────┘
            #                           │
            #                           ▼
            #                ┌─────────────────────┐
            #                │   HUMAN APPROVAL    │
            #                │                     │
            #                │ Approve / Reject /  │
            #                │ Review              │
            #                └─────────────────────┘

#########################################################################
#########################################################################

# 2. RETRIVING PART         
# USER QUERY

# Requirements:
#     Product = Athletic Shoes
#     Quantity = 10,000
#     Max Lead Time = 30 days
#     ISO Required = Yes
#     Max Defect Rate = 2%

# Eligible:
#     Supplier A
#         Lead Time = 25 days
#         ISO = Yes
#         Defect Rate = 1.2%
#         Capacity = 20,000

#     Supplier B
#         Lead Time = 28 days
#         ISO = Yes
#         Defect Rate = 1.8%
#         Capacity = 15,000


# Rejected:
#     Supplier C
#         Reason:
#         Lead Time = 45 days
#         Required <= 30 days

#     Supplier D
#         Reason:
#         Defect Rate = 3.5%
#         Required <= 2%




#    Requirements
#         +
# Eligible Suppliers
#         +
# Rejected Suppliers + Rejection Reasons
#         ↓
#    Hybrid RAG
#         ↓
#  ┌──────┴──────┐
#  ▼             ▼
# BM25        Pinecone
#  │             │
#  └──────┬──────┘
#         ▼
#        RRF
#         ▼
# Cross-Encoder Reranker
#         ▼
# Supporting Supplier Evidence